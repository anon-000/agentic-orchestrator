#!/usr/bin/env python3
import asyncio
import json
import os
import logging
import sys
from aiokafka import AIOKafkaConsumer, AIOKafkaProducer
from dotenv import load_dotenv
from email.message import EmailMessage
import aiosmtplib
import urllib.parse

load_dotenv()

# Kafka / topics
KAFKA = os.getenv('KAFKA_BOOTSTRAP_SERVERS', 'kafka:9092')
CONSUME_TOPIC = os.getenv('CONSUME_TOPIC', 'task.requested')
PRODUCE_TOPIC = os.getenv('PRODUCE_TOPIC', 'task.completed')
CONSUMER_GROUP = os.getenv('CONSUMER_GROUP', 'email-worker-group')

# SMTP config (optional)
SMTP_HOST = os.getenv('SMTP_HOST', '').strip()
SMTP_PORT = int(os.getenv('SMTP_PORT', '587') or 587)
SMTP_USER = os.getenv('SMTP_USER', '').strip() or None
SMTP_PASS = os.getenv('SMTP_PASS', '').strip() or None
FROM_EMAIL = os.getenv('FROM_EMAIL', 'noreply@example.com')
SMTP_TLS = os.getenv('SMTP_TLS', 'true').lower() in ('1', 'true', 'yes')

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | %(levelname)s | %(name)s | %(message)s',
    stream=sys.stdout
)
logger = logging.getLogger("email_worker")


async def send_via_smtp(to: str, subject: str, body: str, html: str = None):
    msg = EmailMessage()
    msg["From"] = FROM_EMAIL
    msg["To"] = to
    msg["Subject"] = subject
    if html:
        msg.set_content(body)
        msg.add_alternative(html, subtype="html")
    else:
        msg.set_content(body)

    try:
        await aiosmtplib.send(
            msg,
            hostname=SMTP_HOST,
            port=SMTP_PORT,
            username=SMTP_USER,
            password=SMTP_PASS,
            start_tls=SMTP_TLS,
        )
        return {"status": "sent"}
    except Exception as e:
        logger.exception("SMTP send failed")
        return {"status": "error", "error": str(e)}


def simulate_mailto(to: str, subject: str, body: str):
    # create a mailto: url so engineers can click/open in local environment
    params = {"subject": subject, "body": body}
    query = urllib.parse.urlencode(params)
    mailto = f"mailto:{urllib.parse.quote(to)}?{query}"
    logger.info("SIMULATED EMAIL (mailto): %s", mailto)
    return {"status": "logged", "mailto": mailto}


async def handle_message(msg_value: bytes, producer: AIOKafkaProducer):
    try:
        data = json.loads(msg_value.decode())
    except Exception:
        logger.exception("Invalid message payload, skipping")
        return

    # Extract payload - handle both direct payload and nested node_config.payload
    raw_payload = data.get("payload") or {}
    
    # Check if payload is nested in node_config
    if "node_config" in raw_payload and "payload" in raw_payload["node_config"]:
        payload = raw_payload["node_config"]["payload"]
        # Merge input_data into context for workflow_input resolution
        input_data = raw_payload.get("input_data", {})
        if "context" in payload and payload["context"].get("workflow_input") == "__MERGE_RUN_INPUT__":
            payload["context"]["workflow_input"] = input_data.get("context_snapshot", {}).get("workflow_input", {})
    else:
        payload = raw_payload

    task_type = payload.get("task_type")
    context = payload.get("context") or {}
    workflow_input = context.get("workflow_input") or {}

    # Determine recipient: explicit address, or lookup via to_field key in workflow input
    to = payload.get("to")
    to_field = payload.get("to_field")
    if not to and to_field:
        to = workflow_input.get(to_field)

    subject = payload.get("subject", "No Subject")
    body = payload.get("body", "")
    html = payload.get("html")
    run_id = data.get("runId")
    node_id = data.get("nodeId")
    node_run_id = data.get("nodeRunId")

    if task_type not in ["send_email", "send-email"]:
        # ignore tasks that aren't email-related
        logger.debug("Skipping non-email task: %s", task_type)
        return

    if not to:
        logger.warning(
            "send_email task missing recipient; run=%s node=%s payload=%s",
            run_id,
            node_id,
            payload,
        )
        # Still emit task.completed with error status so workflow doesn't hang
        completed_event = {
            "type": "task.completed",
            "runId": run_id,
            "nodeId": node_id,
            "nodeRunId": node_run_id,
            "payload": {"status": "error", "error": "Missing recipient email"},
        }
        await producer.send_and_wait(
            PRODUCE_TOPIC, json.dumps(completed_event).encode(), key=(run_id or "").encode()
        )
        logger.info("Emitted task.completed with error for run %s node %s", run_id, node_id)
        return

    if SMTP_HOST:
        result = await send_via_smtp(to, subject, body, html)
    else:
        # Mail simulation: produce a mailto link and log it
        result = simulate_mailto(to, subject, body)

    # Emit task.completed back to orchestrator
    completed_event = {
        "type": "task.completed",
        "runId": run_id,
        "nodeId": node_id,
        "nodeRunId": node_run_id,
        "payload": result,
    }
    await producer.send_and_wait(
        PRODUCE_TOPIC, json.dumps(completed_event).encode(), key=(run_id or "").encode()
    )
    logger.info("Emitted task.completed for run %s node %s -> %s",
                run_id, node_id, result.get("status"))


async def run_worker():
    """Main worker loop - runs indefinitely"""
    consumer = None
    producer = None
    
    try:
        # Initialize producer
        producer = AIOKafkaProducer(bootstrap_servers=KAFKA)
        await producer.start()
        logger.info("Email worker producer connected to %s", KAFKA)
        
        # Initialize consumer
        consumer = AIOKafkaConsumer(
            CONSUME_TOPIC,
            bootstrap_servers=KAFKA,
            group_id=CONSUMER_GROUP,
            auto_offset_reset="earliest",
            enable_auto_commit=True,
            session_timeout_ms=30000,
            heartbeat_interval_ms=10000,
        )
        await consumer.start()
        logger.info("Email worker consumer started, listening on %s", CONSUME_TOPIC)
        
        # Process messages
        async for msg in consumer:
            try:
                await handle_message(msg.value, producer)
                logger.info("Successfully processed message from partition %s offset %s", 
                           msg.partition, msg.offset)
            except Exception as e:
                logger.exception("Error processing message from partition %s offset %s: %s", 
                               msg.partition, msg.offset, str(e))
                # Continue processing other messages even if one fails
                
    except Exception as e:
        logger.exception("Fatal error in worker loop: %s", str(e))
        raise
    finally:
        # Cleanup
        logger.info("Shutting down email worker...")
        if consumer:
            try:
                await consumer.stop()
                logger.info("Consumer stopped")
            except Exception as e:
                logger.error("Error stopping consumer: %s", str(e))
        if producer:
            try:
                await producer.stop()
                logger.info("Producer stopped")
            except Exception as e:
                logger.error("Error stopping producer: %s", str(e))


def main():
    logger.info("=== Starting Email Worker ===")
    logger.info("Kafka: %s", KAFKA)
    logger.info("Consume Topic: %s", CONSUME_TOPIC)
    logger.info("Produce Topic: %s", PRODUCE_TOPIC)
    logger.info("Consumer Group: %s", CONSUMER_GROUP)
    
    try:
        asyncio.run(run_worker())
    except KeyboardInterrupt:
        logger.info("Email worker interrupted by user")
    except Exception as e:
        logger.exception("Email worker crashed: %s", str(e))
        sys.exit(1)


if __name__ == "__main__":
    main()
