import asyncio
import json
from datetime import datetime, date
from decimal import Decimal
from uuid import UUID
from aiokafka import AIOKafkaProducer
from aiokafka.errors import KafkaConnectionError
from src.config import settings
from src.utils.logger import logger


def json_serial(obj):
    """JSON serializer for objects not serializable by default json code"""
    if isinstance(obj, (datetime, date)):
        return obj.isoformat()
    if isinstance(obj, UUID):
        return str(obj)
    if isinstance(obj, Decimal):
        return float(obj)
    raise TypeError(f"Type {type(obj)} not serializable")


class KafkaProducer:
    def __init__(self):
        self._producer = None

    async def start(self):
        if self._producer is not None:
            return

        delay = settings.KAFKA_RETRY_DELAY_SECONDS
        while True:
            try:
                self._producer = AIOKafkaProducer(
                    bootstrap_servers=settings.KAFKA_BOOTSTRAP_SERVERS
                )
                await self._producer.start()
                logger.info("Kafka producer connected")
                break
            except KafkaConnectionError as exc:
                logger.warning(
                    "Kafka broker unreachable (%s); retrying in %s seconds",
                    exc,
                    delay,
                )
                await asyncio.sleep(delay)

    async def stop(self):
        if self._producer is not None:
            await self._producer.stop()
            self._producer = None

    async def emit(self, topic: str, key: str, value: dict):
        if self._producer is None:
            await self.start()
        payload = json.dumps(value, default=json_serial).encode()
        await self._producer.send_and_wait(topic, payload, key=(key or '').encode())
        logger.info(f"Emitted event to {topic}: key={key}")


producer = KafkaProducer()
