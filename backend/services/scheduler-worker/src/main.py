#!/usr/bin/env python3
import asyncio
import json
import logging
import os
import random
import string
import time
from datetime import datetime, timedelta
from typing import Any, Dict, Optional
from croniter import croniter

from aiokafka import AIOKafkaConsumer, AIOKafkaProducer
from aiokafka.errors import KafkaConnectionError
from dotenv import load_dotenv

load_dotenv()

KAFKA = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "kafka:9092")
CONSUME_TOPIC = os.getenv("CONSUME_TOPIC", "task.requested")
PRODUCE_TOPIC = os.getenv("PRODUCE_TOPIC", "task.completed")
CONSUMER_GROUP = os.getenv("CONSUMER_GROUP", "scheduler-worker-group")
RETRY_DELAY = int(os.getenv("KAFKA_RETRY_DELAY_SECONDS", "5"))

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("scheduler_worker")


class SchedulerWorker:
    """Enhanced scheduler worker that handles various scheduling tasks"""
    
    def __init__(self):
        self.consumer = None
        self.producer = None
        self.scheduled_tasks = {}  # In-memory task storage
        
    async def start(self):
        """Start the scheduler worker"""
        self.producer = await self._start_producer()
        self.consumer = await self._start_consumer()
        logger.info("Scheduler Worker started, listening on %s", CONSUME_TOPIC)
        
        # Start background task for cron jobs
        asyncio.create_task(self._cron_scheduler())
        
        try:
            async for msg in self.consumer:
                await self.handle_message(msg.value)
        finally:
            await self.stop()
    
    async def stop(self):
        """Stop the scheduler worker"""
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
                logger.info("Scheduler Worker producer connected to %s", KAFKA)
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
                logger.info("Scheduler Worker consumer subscribed to %s", CONSUME_TOPIC)
                return consumer
            except KafkaConnectionError as exc:
                logger.warning("Kafka not ready (%s); retrying in %s seconds", exc, RETRY_DELAY)
                await asyncio.sleep(RETRY_DELAY)
    
    async def _cron_scheduler(self):
        """Background task to handle cron job scheduling"""
        while True:
            try:
                current_time = datetime.utcnow()
                
                # Check all scheduled tasks
                for task_id, task_info in list(self.scheduled_tasks.items()):
                    if task_info.get("type") == "cron":
                        cron_expr = task_info.get("cron_expression")
                        last_run = task_info.get("last_run")
                        
                        if cron_expr:
                            try:
                                cron = croniter(cron_expr, last_run or current_time)
                                next_run = cron.get_next(datetime)
                                
                                if next_run <= current_time:
                                    await self._execute_scheduled_task(task_id, task_info)
                                    self.scheduled_tasks[task_id]["last_run"] = current_time
                            except Exception as exc:
                                logger.error("Error processing cron task %s: %s", task_id, exc)
                
                await asyncio.sleep(60)  # Check every minute
                
            except Exception as exc:
                logger.exception("Error in cron scheduler")
                await asyncio.sleep(60)
    
    async def handle_message(self, msg_value: bytes) -> None:
        """Handle incoming task message"""
        try:
            data = json.loads(msg_value.decode())
        except Exception:
            logger.exception("Invalid task request payload")
            return
        
        payload = data.get("payload") or {}
        task_type = payload.get("task_type")
        
        # Only handle scheduler tasks
        if task_type not in ["schedule_meeting", "schedule_task", "cron_job", "delay_task"]:
            return
        
        node_run_id = data.get("nodeRunId")
        run_id = data.get("runId")
        node_id = data.get("nodeId")
        
        if not all([node_run_id, run_id, node_id]):
            logger.warning("Missing required identifiers in scheduler task")
            return
        
        start_time = time.time()
        
        try:
            result = await self.execute_scheduler_task(task_type, payload, data)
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
                "Scheduler task completed for node %s in run %s (took %dms)",
                node_id, run_id, execution_time
            )
            
        except Exception as exc:
            execution_time = int((time.time() - start_time) * 1000)
            logger.exception("Scheduler task failed for node %s in run %s", node_id, run_id)
            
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
    
    async def execute_scheduler_task(self, task_type: str, payload: Dict[str, Any], 
                                   data: Dict[str, Any]) -> Dict[str, Any]:
        """Execute the scheduler task based on type"""
        if task_type == "schedule_meeting":
            return await self._schedule_meeting(payload)
        elif task_type == "schedule_task":
            return await self._schedule_task(payload, data)
        elif task_type == "cron_job":
            return await self._schedule_cron_job(payload, data)
        elif task_type == "delay_task":
            return await self._delay_task(payload, data)
        else:
            raise ValueError(f"Unknown scheduler task type: {task_type}")
    
    async def _schedule_meeting(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Schedule a meeting"""
        preferred_slots = payload.get("preferred_slots", [])
        lead = payload.get("context", {}).get("lead", {})
        
        scheduled_slot = self._select_slot(preferred_slots)
        meeting_link = self._generate_meeting_link()
        
        return {
            "status": "scheduled",
            "meeting_link": meeting_link,
            "scheduled_for": scheduled_slot,
            "lead": lead,
            "task_type": "schedule_meeting"
        }
    
    async def _schedule_task(self, payload: Dict[str, Any], data: Dict[str, Any]) -> Dict[str, Any]:
        """Schedule a task for future execution"""
        delay_seconds = payload.get("delay_seconds", 0)
        task_data = payload.get("task_data", {})
        
        if delay_seconds > 0:
            # Schedule for later execution
            task_id = f"task-{data.get('runId')}-{data.get('nodeRunId')}"
            self.scheduled_tasks[task_id] = {
                "type": "delayed",
                "execute_at": datetime.utcnow() + timedelta(seconds=delay_seconds),
                "task_data": task_data,
                "run_id": data.get("runId"),
                "node_id": data.get("nodeId"),
                "node_run_id": data.get("nodeRunId")
            }
            
            return {
                "status": "scheduled",
                "task_id": task_id,
                "execute_at": (datetime.utcnow() + timedelta(seconds=delay_seconds)).isoformat(),
                "delay_seconds": delay_seconds,
                "task_type": "schedule_task"
            }
        else:
            # Execute immediately
            return {
                "status": "executed",
                "task_data": task_data,
                "executed_at": datetime.utcnow().isoformat(),
                "task_type": "schedule_task"
            }
    
    async def _schedule_cron_job(self, payload: Dict[str, Any], data: Dict[str, Any]) -> Dict[str, Any]:
        """Schedule a cron job"""
        cron_expression = payload.get("cron_expression")
        job_name = payload.get("job_name", f"job-{data.get('runId')}")
        
        if not cron_expression:
            raise ValueError("cron_expression is required for cron jobs")
        
        # Validate cron expression
        try:
            croniter(cron_expression, datetime.utcnow())
        except Exception as exc:
            raise ValueError(f"Invalid cron expression: {exc}")
        
        task_id = f"cron-{job_name}-{data.get('runId')}"
        self.scheduled_tasks[task_id] = {
            "type": "cron",
            "cron_expression": cron_expression,
            "job_name": job_name,
            "task_data": payload.get("task_data", {}),
            "run_id": data.get("runId"),
            "node_id": data.get("nodeId"),
            "node_run_id": data.get("nodeRunId"),
            "created_at": datetime.utcnow()
        }
        
        return {
            "status": "scheduled",
            "task_id": task_id,
            "cron_expression": cron_expression,
            "job_name": job_name,
            "next_run": croniter(cron_expression, datetime.utcnow()).get_next(datetime).isoformat(),
            "task_type": "cron_job"
        }
    
    async def _delay_task(self, payload: Dict[str, Any], data: Dict[str, Any]) -> Dict[str, Any]:
        """Delay task execution"""
        delay_seconds = payload.get("delay_seconds", 0)
        
        if delay_seconds > 0:
            await asyncio.sleep(delay_seconds)
        
        return {
            "status": "completed",
            "delay_seconds": delay_seconds,
            "executed_at": datetime.utcnow().isoformat(),
            "task_type": "delay_task"
        }
    
    async def _execute_scheduled_task(self, task_id: str, task_info: Dict[str, Any]):
        """Execute a scheduled task"""
        try:
            if task_info["type"] == "delayed":
                # Execute delayed task
                event = {
                    "type": "scheduled.task.triggered",
                    "runId": task_info["run_id"],
                    "nodeId": task_info["node_id"],
                    "nodeRunId": task_info["node_run_id"],
                    "payload": {
                        "task_id": task_id,
                        "task_data": task_info["task_data"],
                        "triggered_at": datetime.utcnow().isoformat()
                    }
                }
                
                await self.producer.send_and_wait(
                    "scheduled.task.triggered",
                    json.dumps(event).encode(),
                    key=task_info["run_id"].encode(),
                )
                
                # Remove completed task
                del self.scheduled_tasks[task_id]
                
            elif task_info["type"] == "cron":
                # Execute cron job
                event = {
                    "type": "cron.job.executed",
                    "runId": task_info["run_id"],
                    "nodeId": task_info["node_id"],
                    "nodeRunId": task_info["node_run_id"],
                    "payload": {
                        "task_id": task_id,
                        "job_name": task_info["job_name"],
                        "task_data": task_info["task_data"],
                        "executed_at": datetime.utcnow().isoformat()
                    }
                }
                
                await self.producer.send_and_wait(
                    "cron.job.executed",
                    json.dumps(event).encode(),
                    key=task_info["run_id"].encode(),
                )
                
            logger.info("Executed scheduled task %s", task_id)
            
        except Exception as exc:
            logger.exception("Error executing scheduled task %s", task_id)
    
    def _generate_meeting_link(self) -> str:
        """Generate a meeting link"""
        slug = ''.join(random.choices(string.ascii_lowercase + string.digits, k=8))
        return f"https://meet.example.com/{slug}"
    
    def _select_slot(self, preferred_slots: list) -> str:
        """Select a meeting slot"""
        now = datetime.utcnow()
        if preferred_slots:
            return preferred_slots[0]
        return (now + timedelta(days=1)).replace(hour=16, minute=0, second=0).isoformat() + "Z"


async def main():
    """Main entry point"""
    worker = SchedulerWorker()
    try:
        await worker.start()
    except KeyboardInterrupt:
        logger.info("Scheduler Worker interrupted, shutting down")
    finally:
        await worker.stop()


if __name__ == "__main__":
    asyncio.run(main())
