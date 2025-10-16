#!/usr/bin/env python3
import asyncio
import json
import logging
import os
import uuid

from aiokafka import AIOKafkaConsumer, AIOKafkaProducer
from dotenv import load_dotenv

load_dotenv()

KAFKA = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "kafka:9092")
CONSUME_TOPIC = os.getenv("CONSUME_TOPIC", "task.requested")
PRODUCE_TOPIC = os.getenv("PRODUCE_TOPIC", "task.completed")
CONSUMER_GROUP = os.getenv("CONSUMER_GROUP", "crm-worker-group")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("crm_worker")


async def handle_message(msg_value: bytes, producer: AIOKafkaProducer) -> None:
    try:
        data = json.loads(msg_value.decode())
    except Exception:
        logger.exception("Invalid message payload, skipping")
        return

    payload = data.get("payload") or {}
    task_type = payload.get("task_type")
    if task_type not in {"create_crm_record", "crm_update"}:
        return

    context = payload.get("context") or {}
    workflow_input = context.get("workflow_input") or {}
    lead = context.get("lead") or {}
    meeting = payload.get("meeting_details") or context.get("meeting")

    node_run_id = data.get("nodeRunId")

    if task_type == "create_crm_record":
        crm_record_id = str(uuid.uuid4())
        logger.info(
            "Simulating initial CRM record -> user_id=%s email=%s crm_id=%s",
            workflow_input.get("user_id"),
            workflow_input.get("email"),
            crm_record_id,
        )
        result = {
            "status": "created",
            "crm_id": crm_record_id,
            "user_id": workflow_input.get("user_id"),
            "email": workflow_input.get("email"),
        }

    else:
        crm_record_id = payload.get("crm_id") or str(uuid.uuid4())
        result = {
            "status": "updated",
            "crm_id": crm_record_id,
            "lead_id": lead.get("lead_id") or workflow_input.get("user_id"),
            "email": lead.get("email") or workflow_input.get("email"),
            "meeting": meeting,
        }
        logger.info(
            "Simulating CRM update -> crm_id=%s meeting=%s",
            crm_record_id,
            meeting,
        )

    completed_event = {
        "type": "task.completed",
        "runId": data.get("runId"),
        "nodeId": data.get("nodeId"),
        "nodeRunId": node_run_id,
        "payload": result,
    }
    await producer.send_and_wait(
        PRODUCE_TOPIC,
        json.dumps(completed_event).encode(),
        key=(data.get("runId") or "").encode(),
    )
    logger.info(
        "Emitted task.completed for run %s node %s",
        data.get("runId"),
        data.get("nodeId"),
    )


async def consumer_loop() -> None:
    consumer = AIOKafkaConsumer(
        CONSUME_TOPIC,
        bootstrap_servers=KAFKA,
        group_id=CONSUMER_GROUP,
        auto_offset_reset="earliest",
    )
    producer = AIOKafkaProducer(bootstrap_servers=KAFKA)

    await producer.start()
    await consumer.start()
    logger.info("CRM worker started, listening on %s", CONSUME_TOPIC)

    try:
        async for msg in consumer:
            await handle_message(msg.value, producer)
    finally:
        await consumer.stop()
        await producer.stop()


def main() -> None:
    try:
        asyncio.run(consumer_loop())
    except KeyboardInterrupt:
        logger.info("CRM worker interrupted, shutting down.")


if __name__ == "__main__":
    main()
