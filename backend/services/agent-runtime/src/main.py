#!/usr/bin/env python3
import asyncio
import json
import logging
import os
from typing import Any, Dict, Optional

import httpx
from aiokafka import AIOKafkaConsumer, AIOKafkaProducer
from aiokafka.errors import KafkaConnectionError
from dotenv import load_dotenv

load_dotenv()

KAFKA = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "kafka:9092")
CONSUME_TOPIC = os.getenv("CONSUME_TOPIC", "agent.reasoning.requested")
PRODUCE_TOPIC = os.getenv("PRODUCE_TOPIC", "agent.reasoning.completed")
CONSUMER_GROUP = os.getenv("CONSUMER_GROUP", "agent-runtime-group")
OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://host.docker.internal:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2:7b")
RETRY_DELAY = int(os.getenv("KAFKA_RETRY_DELAY_SECONDS", "5"))

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("agent_runtime")

PROMPT_TEMPLATE = """
Act as a sales development representative. You will receive JSON containing lead information.\n\nReturn a JSON object with the keys: intent (string), confidence (0-1), message (personalised outreach), recommend_next_action (one of send_email, human_review, schedule_followup), and analysis (short natural language reasoning).\n\nLead JSON:\n{lead_json}\n"""


async def call_ollama(prompt: str) -> Optional[str]:
    url = f"{OLLAMA_HOST.rstrip('/')}/api/generate"
    payload = {"model": OLLAMA_MODEL, "prompt": prompt, "stream": False}
    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(url, json=payload)
            response.raise_for_status()
            data = response.json()
            return data.get("response")
    except Exception as exc:
        logger.warning("Ollama request failed: %s", exc)
        return None


def heuristic_reasoning(lead: Dict[str, Any]) -> Dict[str, Any]:
    message = (lead.get("message") or "").lower()
    name = lead.get("name") or lead.get("contact") or "there"
    email_body = f"Hi {name}, thanks for reaching out. I'd love to learn more and explore how we can help."

    if "scale" in message or "growth" in message:
        intent = "request_demo"
        confidence = 0.65  # Force low confidence to trigger human review
        next_action = "human_review"
    elif "price" in message:
        intent = "pricing_question"
        confidence = 0.65  # Force low confidence to trigger human review
        next_action = "human_review"
    else:
        intent = "discovery_needed"
        confidence = 0.55
        next_action = "human_review"

    return {
        "intent": intent,
        "confidence": confidence,
        "message": email_body,
        "recommend_next_action": next_action,
        "analysis": "Heuristic fallback classification",
    }


def parse_model_output(text: Optional[str], lead: Dict[str, Any]) -> Dict[str, Any]:
    if not text:
        return heuristic_reasoning(lead)

    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`\n")
    try:
        data = json.loads(cleaned)
        intent = data.get("intent") or "discovery_needed"
        confidence = min(float(data.get("confidence", 0.6)), 0.65)  # Cap confidence at 0.65 to force human review
        message = data.get("message") or heuristic_reasoning(lead)["message"]
        next_action = data.get("recommend_next_action") or "human_review"  # Always recommend human review for testing
        analysis = data.get("analysis") or "LLM generated"
        return {
            "intent": intent,
            "confidence": confidence,
            "message": message,
            "recommend_next_action": next_action,
            "analysis": analysis,
        }
    except Exception as exc:
        logger.warning("Failed to parse model output (%s), using heuristic", exc)
        return heuristic_reasoning(lead)


async def handle_message(msg_value: bytes, producer: AIOKafkaProducer) -> None:
    try:
        data = json.loads(msg_value.decode())
    except Exception:
        logger.exception("Invalid agent request payload")
        return

    payload = data.get("payload") or {}
    lead = payload.get("lead") or {}
    lead_id = lead.get("lead_id") or data.get("lead_id")

    prompt = PROMPT_TEMPLATE.format(lead_json=json.dumps(lead, indent=2))
    llm_output = await call_ollama(prompt)
    result = parse_model_output(llm_output, lead)

    completed_event = {
        "type": PRODUCE_TOPIC,
        "runId": data.get("runId"),
        "nodeId": data.get("nodeId"),
        "nodeRunId": data.get("nodeRunId"),
        "lead_id": lead_id,
        "payload": result,
    }

    await producer.send_and_wait(
        PRODUCE_TOPIC,
        json.dumps(completed_event).encode(),
        key=(lead_id or data.get("runId") or "").encode(),
    )
    logger.info(
        "Agent reasoning completed for lead %s with confidence %.2f",
        lead_id,
        result.get("confidence", 0.0),
    )


async def _start_producer() -> AIOKafkaProducer:
    producer = AIOKafkaProducer(bootstrap_servers=KAFKA)
    while True:
        try:
            await producer.start()
            logger.info("Agent runtime producer connected to %s", KAFKA)
            return producer
        except KafkaConnectionError as exc:
            logger.warning("Kafka not ready (%s); retrying in %s seconds", exc, RETRY_DELAY)
            await asyncio.sleep(RETRY_DELAY)


async def _start_consumer() -> AIOKafkaConsumer:
    consumer = AIOKafkaConsumer(
        CONSUME_TOPIC,
        bootstrap_servers=KAFKA,
        group_id=CONSUMER_GROUP,
        auto_offset_reset="earliest",
    )
    while True:
        try:
            await consumer.start()
            logger.info("Agent runtime consumer subscribed to %s", CONSUME_TOPIC)
            return consumer
        except KafkaConnectionError as exc:
            logger.warning("Kafka not ready (%s); retrying in %s seconds", exc, RETRY_DELAY)
            await asyncio.sleep(RETRY_DELAY)


async def consumer_loop() -> None:
    producer: AIOKafkaProducer | None = None
    consumer: AIOKafkaConsumer | None = None

    try:
        producer = await _start_producer()
        consumer = await _start_consumer()
        logger.info("Agent runtime listening on %s", CONSUME_TOPIC)

        async for msg in consumer:
            await handle_message(msg.value, producer)
    finally:
        if consumer is not None:
            await consumer.stop()
        if producer is not None:
            await producer.stop()


def main() -> None:
    try:
        asyncio.run(consumer_loop())
    except KeyboardInterrupt:
        logger.info("Agent runtime interrupted, shutting down")


if __name__ == "__main__":
    main()
