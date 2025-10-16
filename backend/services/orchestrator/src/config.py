from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    KAFKA_BOOTSTRAP_SERVERS: str = "localhost:9092"
    DATABASE_URL: str = (
        "postgresql+asyncpg://orchestrator:orchestrator@localhost:5432/orchestrator"
    )
    REDIS_URL: str = "redis://localhost:6379/0"
    KAFKA_CONSUMER_GROUP: str = "orchestrator-consumer-group"
    EVENT_TOPICS: List[str] = [
        "lead.submitted",
        "agent.reasoning.completed",
        "human.input.completed",
        "task.completed",
        "user.booked_meeting",
        "workflow.triggered",
        "webhook.received",
        "agentic.task.completed",
    ]
    TASK_REQUEST_TOPIC: str = "task.requested"
    TASK_COMPLETED_TOPIC: str = "task.completed"
    HUMAN_INPUT_REQUESTED_TOPIC: str = "human.input.requested"
    HUMAN_INPUT_COMPLETED_TOPIC: str = "human.input.completed"
    AGENT_REQUEST_TOPIC: str = "agent.reasoning.requested"
    AGENT_COMPLETED_TOPIC: str = "agent.reasoning.completed"
    LEAD_SUBMITTED_TOPIC: str = "lead.submitted"
    USER_BOOKED_EVENT_TOPIC: str = "user.booked_meeting"
    SALES_DISCOVERY_COMPLETED_TOPIC: str = "workflow.sales_discovery.completed"
    AGENT_CONFIDENCE_THRESHOLD: float = 0.7
    SALES_DISCOVERY_WORKFLOW_ID: str = "9f7f5b1c-63a1-44d6-a9d4-70906cbab768"
    SALES_DISCOVERY_NODE_IDS: dict = {
        "agent_classify_intent": "9f7f5b1c-63a1-44d6-a9d4-70906cbab769",
        "human_review": "9f7f5b1c-63a1-44d6-a9d4-70906cbab76a",
        "send_email": "9f7f5b1c-63a1-44d6-a9d4-70906cbab76b",
        "schedule_meeting": "9f7f5b1c-63a1-44d6-a9d4-70906cbab76c",
        "crm_update": "9f7f5b1c-63a1-44d6-a9d4-70906cbab76d",
    }
    KAFKA_RETRY_DELAY_SECONDS: int = 5


settings = Settings()
