#!/usr/bin/env python3
import asyncio
import json
import logging
import os
import time
from typing import Any, Dict, Optional
import httpx
from aiokafka import AIOKafkaConsumer, AIOKafkaProducer
from aiokafka.errors import KafkaConnectionError
from dotenv import load_dotenv

load_dotenv()

KAFKA = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "kafka:9092")
CONSUME_TOPIC = os.getenv("CONSUME_TOPIC", "task.requested")
PRODUCE_TOPIC = os.getenv("PRODUCE_TOPIC", "task.completed")
CONSUMER_GROUP = os.getenv("CONSUMER_GROUP", "api-call-worker-group")
RETRY_DELAY = int(os.getenv("KAFKA_RETRY_DELAY_SECONDS", "5"))
DEFAULT_TIMEOUT = int(os.getenv("DEFAULT_TIMEOUT_SECONDS", "30"))

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("api_call_worker")


class APICallWorker:
    """Generic API call worker that can handle various HTTP requests"""
    
    def __init__(self):
        self.consumer = None
        self.producer = None
        
    async def start(self):
        """Start the worker"""
        self.producer = await self._start_producer()
        self.consumer = await self._start_consumer()
        logger.info("API Call Worker started, listening on %s", CONSUME_TOPIC)
        
        try:
            async for msg in self.consumer:
                await self.handle_message(msg.value)
        finally:
            await self.stop()
    
    async def stop(self):
        """Stop the worker"""
        if self.consumer:
            await self.consumer.stop()
        if self.producer:
            await self.producer.stop()
    
    async def _start_producer(self) -> AIOKafkaProducer:
        """Start Kafka producer"""
        producer = AIOKafkaProducer(bootstrap_servers=KAFKA)
        while True:
            try:
                await producer.start()
                logger.info("API Call Worker producer connected to %s", KAFKA)
                return producer
            except KafkaConnectionError as exc:
                logger.warning("Kafka not ready (%s); retrying in %s seconds", exc, RETRY_DELAY)
                await asyncio.sleep(RETRY_DELAY)
    
    async def _start_consumer(self) -> AIOKafkaConsumer:
        """Start Kafka consumer"""
        consumer = AIOKafkaConsumer(
            CONSUME_TOPIC,
            bootstrap_servers=KAFKA,
            group_id=CONSUMER_GROUP,
            auto_offset_reset="earliest",
        )
        while True:
            try:
                await consumer.start()
                logger.info("API Call Worker consumer subscribed to %s", CONSUME_TOPIC)
                return consumer
            except KafkaConnectionError as exc:
                logger.warning("Kafka not ready (%s); retrying in %s seconds", exc, RETRY_DELAY)
                await asyncio.sleep(RETRY_DELAY)
    
    async def handle_message(self, msg_value: bytes) -> None:
        """Handle incoming task message"""
        try:
            data = json.loads(msg_value.decode())
        except Exception:
            logger.exception("Invalid task request payload")
            return
        
        payload = data.get("payload") or {}
        task_type = payload.get("task_type")
        
        # Only handle API call tasks
        if task_type not in ["api_call", "http_request", "rest_api"]:
            return
        
        node_run_id = data.get("nodeRunId")
        run_id = data.get("runId")
        node_id = data.get("nodeId")
        
        if not all([node_run_id, run_id, node_id]):
            logger.warning("Missing required identifiers in API call task")
            return
        
        start_time = time.time()
        
        try:
            result = await self.execute_api_call(payload)
            execution_time = int((time.time() - start_time) * 1000)
            
            # Send success event
            completed_event = {
                "type": PRODUCE_TOPIC,
                "runId": run_id,
                "nodeId": node_id,
                "nodeRunId": node_run_id,
                "payload": {
                    "status": "completed",
                    "result": result,
                    "execution_time_ms": execution_time,
                    "task_type": task_type
                }
            }
            
            await self.producer.send_and_wait(
                PRODUCE_TOPIC,
                json.dumps(completed_event).encode(),
                key=run_id.encode(),
            )
            
            logger.info(
                "API call completed for node %s in run %s (took %dms)",
                node_id, run_id, execution_time
            )
            
        except Exception as exc:
            execution_time = int((time.time() - start_time) * 1000)
            logger.exception("API call failed for node %s in run %s", node_id, run_id)
            
            # Send failure event
            failed_event = {
                "type": "task.failed",
                "runId": run_id,
                "nodeId": node_id,
                "nodeRunId": node_run_id,
                "payload": {
                    "status": "failed",
                    "error": str(exc),
                    "execution_time_ms": execution_time,
                    "task_type": task_type
                }
            }
            
            await self.producer.send_and_wait(
                "task.failed",
                json.dumps(failed_event).encode(),
                key=run_id.encode(),
            )
    
    async def execute_api_call(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Execute the actual API call"""
        url = payload.get("url")
        method = payload.get("method", "GET").upper()
        headers = payload.get("headers", {})
        params = payload.get("params", {})
        data = payload.get("data")
        timeout = payload.get("timeout", DEFAULT_TIMEOUT)
        
        if not url:
            raise ValueError("URL is required for API call")
        
        # Prepare request data
        request_data = None
        if data:
            if isinstance(data, dict):
                if headers.get("Content-Type") == "application/json":
                    request_data = json.dumps(data)
                else:
                    request_data = data
            else:
                request_data = data
        
        # Set default headers
        if method in ["POST", "PUT", "PATCH"] and not headers.get("Content-Type"):
            if isinstance(data, dict):
                headers["Content-Type"] = "application/json"
            else:
                headers["Content-Type"] = "application/x-www-form-urlencoded"
        
        logger.info("Making %s request to %s", method, url)
        
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.request(
                method=method,
                url=url,
                headers=headers,
                params=params,
                content=request_data
            )
            
            # Parse response
            response_data = {
                "status_code": response.status_code,
                "headers": dict(response.headers),
                "url": str(response.url)
            }
            
            # Try to parse JSON response
            try:
                response_data["json"] = response.json()
            except:
                response_data["text"] = response.text
            
            # Check for HTTP errors
            if response.status_code >= 400:
                error_msg = f"HTTP {response.status_code}: {response.text}"
                if response_data.get("json"):
                    error_msg = f"HTTP {response.status_code}: {response_data['json']}"
                raise httpx.HTTPStatusError(error_msg, request=response.request, response=response)
            
            return response_data


async def main():
    """Main entry point"""
    worker = APICallWorker()
    try:
        await worker.start()
    except KeyboardInterrupt:
        logger.info("API Call Worker interrupted, shutting down")
    finally:
        await worker.stop()


if __name__ == "__main__":
    asyncio.run(main())
