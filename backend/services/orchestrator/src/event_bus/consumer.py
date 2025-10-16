import asyncio
import json
from aiokafka import AIOKafkaConsumer
from aiokafka.errors import KafkaConnectionError
from src.config import settings
from src.utils.logger import logger


class KafkaConsumer:
    def __init__(self):
        self._consumer = None
        self._event_processor = None
        self._running = False
        self._task = None

    async def start(self, event_processor=None):
        """Start consumer with optional event processor"""
        # Use provided event processor or default
        self._event_processor = event_processor or self._default_process_event
        self._running = True

        delay = settings.KAFKA_RETRY_DELAY_SECONDS
        
        # Keep consumer running with automatic reconnection
        while self._running:
            try:
                consumer = AIOKafkaConsumer(
                    *settings.EVENT_TOPICS,
                    bootstrap_servers=settings.KAFKA_BOOTSTRAP_SERVERS,
                    group_id=settings.KAFKA_CONSUMER_GROUP,
                    auto_offset_reset="earliest",
                )
                await consumer.start()
                logger.info("Kafka consumer connected")
                self._consumer = consumer
                
                # Consume messages
                async for msg in self._consumer:
                    if not self._running:
                        break
                    try:
                        payload = json.loads(msg.value.decode())
                        # Add topic and key to payload for enhanced processing
                        payload['topic'] = msg.topic
                        payload['key'] = msg.key.decode() if msg.key else None
                    except Exception as e:
                        logger.exception('Failed to decode message')
                        continue
                    # spawn task to process so consumer loop isn't blocked
                    asyncio.create_task(self._event_processor(payload))
                    
            except KafkaConnectionError as exc:
                logger.warning(
                    "Kafka connection lost (%s); reconnecting in %s seconds",
                    exc,
                    delay,
                )
                if self._consumer is not None:
                    try:
                        await self._consumer.stop()
                    except Exception:
                        pass
                    self._consumer = None
                await asyncio.sleep(delay)
            except Exception as exc:
                logger.exception("Unexpected error in consumer loop")
                if self._consumer is not None:
                    try:
                        await self._consumer.stop()
                    except Exception:
                        pass
                    self._consumer = None
                await asyncio.sleep(delay)
        
        # Clean up consumer on exit
        if self._consumer is not None:
            try:
                await self._consumer.stop()
                logger.info("Kafka consumer stopped")
            except Exception:
                pass
            self._consumer = None

    async def stop(self):
        """Stop the consumer gracefully"""
        logger.info("Stopping Kafka consumer...")
        self._running = False
        if self._consumer is not None:
            try:
                await self._consumer.stop()
                logger.info("Kafka consumer stopped")
            except Exception:
                pass
            self._consumer = None

    async def _default_process_event(self, event):
        """Default event processor for backward compatibility"""
        from src.core.orchestrator import process_event
        await process_event(event)


consumer = KafkaConsumer()
