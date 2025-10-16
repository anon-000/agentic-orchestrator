### FILE: services/api-dashboard/src/kafka_producer.py
import asyncio
import json
from aiokafka import AIOKafkaProducer
from aiokafka.errors import KafkaConnectionError
import os

KAFKA_BOOTSTRAP = os.getenv('KAFKA_BOOTSTRAP_SERVERS', 'kafka:9092')

class Producer:
    def __init__(self):
        self._producer = None
        self._lock = asyncio.Lock()

    async def _ensure_started(self):
        if self._producer is not None:
            return

        async with self._lock:
            if self._producer is not None:
                return

            producer = AIOKafkaProducer(bootstrap_servers=KAFKA_BOOTSTRAP)
            delay = int(os.getenv("KAFKA_RETRY_DELAY_SECONDS", "5"))
            while True:
                try:
                    await producer.start()
                    self._producer = producer
                    break
                except KafkaConnectionError as exc:
                    await producer.stop()
                    await asyncio.sleep(delay)

    async def start(self):
        await self._ensure_started()

    async def stop(self):
        if self._producer is not None:
            await self._producer.stop()
            self._producer = None

    async def emit(self, topic: str, key: str, value: dict):
        await self._ensure_started()
        payload = json.dumps(value).encode()
        await self._producer.send_and_wait(topic, payload, key=(key or '').encode())

producer = Producer()
