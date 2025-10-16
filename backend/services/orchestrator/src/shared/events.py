# FILE: shared/python-sdk/shared/events.py
from typing import Dict, Any, Optional, List
from dataclasses import dataclass
from enum import Enum
import uuid
from datetime import datetime


class EventType(Enum):
    # Workflow Events
    WORKFLOW_TRIGGERED = "workflow.triggered"
    WORKFLOW_STARTED = "workflow.started"
    WORKFLOW_COMPLETED = "workflow.completed"
    WORKFLOW_FAILED = "workflow.failed"
    WORKFLOW_PAUSED = "workflow.paused"
    WORKFLOW_RESUMED = "workflow.resumed"
    WORKFLOW_CANCELLED = "workflow.cancelled"
    
    # Node Events
    NODE_STARTED = "node.started"
    NODE_COMPLETED = "node.completed"
    NODE_FAILED = "node.failed"
    NODE_SKIPPED = "node.skipped"
    NODE_RETRY = "node.retry"
    
    # Task Events
    TASK_REQUESTED = "task.requested"
    TASK_COMPLETED = "task.completed"
    TASK_FAILED = "task.failed"
    
    # Agent Events
    AGENT_REQUESTED = "agent.requested"
    AGENT_COMPLETED = "agent.completed"
    AGENT_FAILED = "agent.failed"
    
    # Human-in-the-Loop Events
    HUMAN_TASK_CREATED = "human.task.created"
    HUMAN_TASK_ASSIGNED = "human.task.assigned"
    HUMAN_TASK_COMPLETED = "human.task.completed"
    HUMAN_TASK_REJECTED = "human.task.rejected"
    HUMAN_TASK_EXPIRED = "human.task.expired"
    
    # Webhook Events
    WEBHOOK_RECEIVED = "webhook.received"
    WEBHOOK_PROCESSED = "webhook.processed"
    
    # Scheduler Events
    SCHEDULED_TASK_TRIGGERED = "scheduled.task.triggered"
    CRON_JOB_EXECUTED = "cron.job.executed"
    
    # Error and Recovery Events
    ERROR_OCCURRED = "error.occurred"
    RECOVERY_ATTEMPTED = "recovery.attempted"
    RECOVERY_COMPLETED = "recovery.completed"
    
    # State Management Events
    STATE_SNAPSHOT_CREATED = "state.snapshot.created"
    STATE_RESTORED = "state.restored"


class NodeType(Enum):
    AGENTIC_WORKER = "agentic-worker"
    EMAIL_WORKER = "email-worker"
    API_CALL_WORKER = "api-call-worker"
    WEBHOOK_LISTENER = "webhook-listener"
    SCHEDULER_WORKER = "scheduler-worker"
    HUMAN_TASK = "human-task"
    CONDITIONAL_NODE = "conditional-node"
    PARALLEL_NODE = "parallel-node"
    MERGE_NODE = "merge-node"


class WorkflowStatus(Enum):
    DRAFT = "draft"
    PUBLISHED = "published"
    ARCHIVED = "archived"


class RunStatus(Enum):
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    PAUSED = "paused"
    CANCELLED = "cancelled"
    WAITING = "waiting"


class NodeRunStatus(Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"
    WAITING = "waiting"


class HumanTaskStatus(Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    REJECTED = "rejected"
    EXPIRED = "expired"


class HumanTaskType(Enum):
    REVIEW = "review"
    APPROVAL = "approval"
    INPUT = "input"
    DECISION = "decision"


@dataclass
class BaseEvent:
    """Base event structure"""
    event_type: str
    event_id: str
    timestamp: datetime
    workflow_id: Optional[str] = None
    run_id: Optional[str] = None
    node_id: Optional[str] = None
    payload: Optional[Dict[str, Any]] = None
    meta: Optional[Dict[str, Any]] = None
    
    def __post_init__(self):
        if not self.event_id:
            self.event_id = str(uuid.uuid4())
        if not self.timestamp:
            self.timestamp = datetime.utcnow()


@dataclass
class WorkflowEvent(BaseEvent):
    """Workflow-level events"""
    trigger_type: Optional[str] = None  # manual, webhook, scheduled, event
    trigger_data: Optional[Dict[str, Any]] = None
    input_data: Optional[Dict[str, Any]] = None


@dataclass
class NodeEvent(BaseEvent):
    """Node-level events"""
    node_run_id: Optional[str] = None
    node_type: Optional[str] = None
    execution_time_ms: Optional[int] = None
    retry_count: Optional[int] = None


@dataclass
class TaskEvent(BaseEvent):
    """Task execution events"""
    task_type: Optional[str] = None
    task_config: Optional[Dict[str, Any]] = None
    result_data: Optional[Dict[str, Any]] = None


@dataclass
class HumanTaskEvent(BaseEvent):
    """Human-in-the-loop events"""
    task_id: Optional[str] = None
    task_type: Optional[str] = None
    assigned_to: Optional[str] = None
    priority: Optional[str] = None
    due_at: Optional[datetime] = None
    response_data: Optional[Dict[str, Any]] = None


@dataclass
class WebhookEvent(BaseEvent):
    """Webhook events"""
    endpoint_path: Optional[str] = None
    method: Optional[str] = None
    headers: Optional[Dict[str, str]] = None
    query_params: Optional[Dict[str, str]] = None


@dataclass
class ErrorEvent(BaseEvent):
    """Error and recovery events"""
    error_type: Optional[str] = None
    error_message: Optional[str] = None
    stack_trace: Optional[str] = None
    recovery_action: Optional[str] = None


# Event Factory Functions
def create_workflow_event(
    event_type: EventType,
    workflow_id: str,
    run_id: Optional[str] = None,
    payload: Optional[Dict[str, Any]] = None,
    **kwargs
) -> WorkflowEvent:
    """Create a workflow event"""
    return WorkflowEvent(
        event_type=event_type.value,
        event_id=str(uuid.uuid4()),
        timestamp=datetime.utcnow(),
        workflow_id=workflow_id,
        run_id=run_id,
        payload=payload,
        **kwargs
    )


def create_node_event(
    event_type: EventType,
    workflow_id: str,
    run_id: str,
    node_id: str,
    node_run_id: Optional[str] = None,
    payload: Optional[Dict[str, Any]] = None,
    **kwargs
) -> NodeEvent:
    """Create a node event"""
    return NodeEvent(
        event_type=event_type.value,
        event_id=str(uuid.uuid4()),
        timestamp=datetime.utcnow(),
        workflow_id=workflow_id,
        run_id=run_id,
        node_id=node_id,
        node_run_id=node_run_id,
        payload=payload,
        **kwargs
    )


def create_task_event(
    event_type: EventType,
    workflow_id: str,
    run_id: str,
    node_id: str,
    node_run_id: str,
    task_type: str,
    payload: Optional[Dict[str, Any]] = None,
    **kwargs
) -> TaskEvent:
    """Create a task event"""
    return TaskEvent(
        event_type=event_type.value,
        event_id=str(uuid.uuid4()),
        timestamp=datetime.utcnow(),
        workflow_id=workflow_id,
        run_id=run_id,
        node_id=node_id,
        node_run_id=node_run_id,
        task_type=task_type,
        payload=payload,
        **kwargs
    )


def create_human_task_event(
    event_type: EventType,
    workflow_id: str,
    run_id: str,
    node_id: str,
    node_run_id: str,
    task_id: str,
    payload: Optional[Dict[str, Any]] = None,
    **kwargs
) -> HumanTaskEvent:
    """Create a human task event"""
    return HumanTaskEvent(
        event_type=event_type.value,
        event_id=str(uuid.uuid4()),
        timestamp=datetime.utcnow(),
        workflow_id=workflow_id,
        run_id=run_id,
        node_id=node_id,
        task_id=task_id,
        payload=payload,
        **kwargs
    )


def create_error_event(
    event_type: EventType,
    workflow_id: str,
    run_id: str,
    node_id: Optional[str] = None,
    error_message: Optional[str] = None,
    payload: Optional[Dict[str, Any]] = None,
    **kwargs
) -> ErrorEvent:
    """Create an error event"""
    return ErrorEvent(
        event_type=event_type.value,
        event_id=str(uuid.uuid4()),
        timestamp=datetime.utcnow(),
        workflow_id=workflow_id,
        run_id=run_id,
        node_id=node_id,
        error_message=error_message,
        payload=payload,
        **kwargs
    )


# Standardized Kafka Topics
class KafkaTopics:
    # Workflow Topics
    WORKFLOW_TRIGGERED = "workflow.triggered"
    WORKFLOW_COMPLETED = "workflow.completed"
    WORKFLOW_EVENTS = "workflow.events"
    
    # Task Topics
    TASK_REQUESTED = "task.requested"
    TASK_COMPLETED = "task.completed"
    TASK_FAILED = "task.failed"
    
    # Agent Topics
    AGENT_REQUESTED = "agent.requested"
    AGENT_COMPLETED = "agent.completed"
    AGENT_FAILED = "agent.failed"
    
    # Human Task Topics
    HUMAN_TASK_CREATED = "human.task.created"
    HUMAN_TASK_COMPLETED = "human.task.completed"
    
    # Webhook Topics
    WEBHOOK_RECEIVED = "webhook.received"
    
    # Scheduler Topics
    SCHEDULED_TASK_TRIGGERED = "scheduled.task.triggered"
    
    # Error Topics
    ERROR_EVENTS = "error.events"
    
    # State Topics
    STATE_EVENTS = "state.events"


# Event Serialization Helpers
def event_to_dict(event: BaseEvent) -> Dict[str, Any]:
    """Convert event to dictionary for Kafka serialization"""
    return {
        "event_type": event.event_type,
        "event_id": event.event_id,
        "timestamp": event.timestamp.isoformat(),
        "workflow_id": event.workflow_id,
        "run_id": event.run_id,
        "node_id": event.node_id,
        "payload": event.payload,
        "meta": event.meta,
        **{k: v for k, v in event.__dict__.items() 
           if k not in ["event_type", "event_id", "timestamp", "workflow_id", "run_id", "node_id", "payload", "meta"]}
    }


def dict_to_event(data: Dict[str, Any], event_class: type = BaseEvent) -> BaseEvent:
    """Convert dictionary to event object"""
    # Convert timestamp string back to datetime
    if "timestamp" in data and isinstance(data["timestamp"], str):
        data["timestamp"] = datetime.fromisoformat(data["timestamp"])
    
    return event_class(**data)
