# FILE: services/orchestrator/src/state/models.py
from sqlalchemy import (
    Column, String, JSON, TIMESTAMP, text, Table, MetaData, Boolean, Integer, Text, ForeignKey
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

Base = declarative_base()

class Workflow(Base):
    __tablename__ = 'workflows'
    id = Column(UUID(as_uuid=True), primary_key=True)
    name = Column(String, nullable=False)
    description = Column(Text)
    created_by = Column(String)
    status = Column(String, default='draft')  # draft, published, archived
    version = Column(Integer, default=1)
    is_template = Column(Boolean, default=False)
    tags = Column(JSON)  # For categorization
    spec = Column(JSON)  # Workflow specification
    variables = Column(JSON)  # Input/output variable definitions
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now())
    updated_at = Column(TIMESTAMP(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    nodes = relationship("Node", back_populates="workflow", cascade="all, delete-orphan")
    connections = relationship("NodeConnection", back_populates="workflow", cascade="all, delete-orphan")
    runs = relationship("WorkflowRun", back_populates="workflow")


class Node(Base):
    __tablename__ = 'nodes'
    id = Column(UUID(as_uuid=True), primary_key=True)
    workflow_id = Column(UUID(as_uuid=True), ForeignKey('workflows.id'))
    type = Column(String, nullable=False)  # agentic-worker, email-worker, api-call-worker, webhook-listener, scheduler-worker, human-task
    name = Column(String, nullable=False)
    description = Column(Text)
    config = Column(JSON)  # Node-specific configuration
    position = Column(JSON)  # UI position {x, y}
    inputs = Column(JSON)  # Input schema definition
    outputs = Column(JSON)  # Output schema definition
    retry_config = Column(JSON)  # Retry policy
    timeout_seconds = Column(Integer, default=300)
    is_start_node = Column(Boolean, default=False)
    is_end_node = Column(Boolean, default=False)
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now())
    updated_at = Column(TIMESTAMP(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    workflow = relationship("Workflow", back_populates="nodes")
    incoming_connections = relationship("NodeConnection", foreign_keys="NodeConnection.to_node", back_populates="to_node_obj")
    outgoing_connections = relationship("NodeConnection", foreign_keys="NodeConnection.from_node", back_populates="from_node_obj")
    runs = relationship("NodeRun", back_populates="node")


class NodeConnection(Base):
    __tablename__ = 'node_connections'
    id = Column(UUID(as_uuid=True), primary_key=True)
    workflow_id = Column(UUID(as_uuid=True), ForeignKey('workflows.id'))
    from_node = Column(UUID(as_uuid=True), ForeignKey('nodes.id'))
    to_node = Column(UUID(as_uuid=True), ForeignKey('nodes.id'))
    condition = Column(JSON)  # Conditional logic for routing
    label = Column(String)  # Connection label for UI
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now())
    
    # Relationships
    workflow = relationship("Workflow", back_populates="connections")
    from_node_obj = relationship("Node", foreign_keys=[from_node], back_populates="outgoing_connections")
    to_node_obj = relationship("Node", foreign_keys=[to_node], back_populates="incoming_connections")


class WorkflowRun(Base):
    __tablename__ = 'workflow_runs'
    id = Column(UUID(as_uuid=True), primary_key=True)
    workflow_id = Column(UUID(as_uuid=True), ForeignKey('workflows.id'))
    status = Column(String, default='running')  # running, completed, failed, paused, cancelled
    external_ref = Column(String)  # External reference (e.g., lead_id, order_id)
    trigger_type = Column(String)  # manual, webhook, scheduled, event
    trigger_data = Column(JSON)  # Data that triggered the workflow
    input_data = Column(JSON)  # Initial input data
    current_state = Column(JSON)  # Current execution state
    error_message = Column(Text)  # Error details if failed
    retry_count = Column(Integer, default=0)
    max_retries = Column(Integer, default=3)
    started_at = Column(TIMESTAMP(timezone=True), server_default=func.now())
    completed_at = Column(TIMESTAMP(timezone=True))
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now())
    updated_at = Column(TIMESTAMP(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    workflow = relationship("Workflow", back_populates="runs")
    node_runs = relationship("NodeRun", back_populates="workflow_run", cascade="all, delete-orphan")
    human_tasks = relationship("HumanTask", back_populates="workflow_run", cascade="all, delete-orphan")
    events = relationship("EventLog", back_populates="workflow_run")


class NodeRun(Base):
    __tablename__ = 'node_runs'
    id = Column(UUID(as_uuid=True), primary_key=True)
    run_id = Column(UUID(as_uuid=True), ForeignKey('workflow_runs.id'))
    node_id = Column(UUID(as_uuid=True), ForeignKey('nodes.id'))
    status = Column(String, default='pending')  # pending, running, completed, failed, skipped
    input_data = Column(JSON)
    output_data = Column(JSON)
    error_message = Column(Text)
    retry_count = Column(Integer, default=0)
    execution_time_ms = Column(Integer)  # Execution time in milliseconds
    started_at = Column(TIMESTAMP(timezone=True))
    completed_at = Column(TIMESTAMP(timezone=True))
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now())
    updated_at = Column(TIMESTAMP(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    workflow_run = relationship("WorkflowRun", back_populates="node_runs")
    node = relationship("Node", back_populates="runs")
    human_tasks = relationship("HumanTask", back_populates="node_run", cascade="all, delete-orphan")


class HumanTask(Base):
    __tablename__ = 'human_tasks'
    id = Column(UUID(as_uuid=True), primary_key=True)
    run_id = Column(UUID(as_uuid=True), ForeignKey('workflow_runs.id'))
    node_run_id = Column(UUID(as_uuid=True), ForeignKey('node_runs.id'))
    task_type = Column(String, default='review')  # review, approval, input, decision
    assigned_to = Column(String)  # User ID or email
    title = Column(String, nullable=False)
    description = Column(Text)
    prompt = Column(JSON)  # Task prompt and context
    response = Column(JSON)  # Human response
    status = Column(String, default='pending')  # pending, in_progress, completed, rejected, expired
    priority = Column(String, default='medium')  # low, medium, high, urgent
    due_at = Column(TIMESTAMP(timezone=True))
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now())
    completed_at = Column(TIMESTAMP(timezone=True))
    
    # Relationships
    workflow_run = relationship("WorkflowRun", back_populates="human_tasks")
    node_run = relationship("NodeRun", back_populates="human_tasks")


class EventLog(Base):
    __tablename__ = 'events'
    id = Column(UUID(as_uuid=True), primary_key=True)
    topic = Column(String, nullable=False)
    key = Column(String)
    event_type = Column(String, nullable=False)
    workflow_id = Column(UUID(as_uuid=True), ForeignKey('workflows.id'))
    run_id = Column(UUID(as_uuid=True), ForeignKey('workflow_runs.id'))
    node_id = Column(UUID(as_uuid=True), ForeignKey('nodes.id'))
    payload = Column(JSON)
    meta = Column(JSON)  # Additional metadata
    processed = Column(Boolean, default=False)
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now())
    
    # Relationships
    workflow_run = relationship("WorkflowRun", back_populates="events")


class Snapshot(Base):
    __tablename__ = 'snapshots'
    id = Column(UUID(as_uuid=True), primary_key=True)
    run_id = Column(UUID(as_uuid=True), ForeignKey('workflow_runs.id'))
    snapshot_data = Column(JSON)  # Complete state snapshot
    event_id = Column(UUID(as_uuid=True), ForeignKey('events.id'))
    snapshot_type = Column(String, default='checkpoint')  # checkpoint, error, completion
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now())


class WebhookEndpoint(Base):
    __tablename__ = 'webhook_endpoints'
    id = Column(UUID(as_uuid=True), primary_key=True)
    workflow_id = Column(UUID(as_uuid=True), ForeignKey('workflows.id'))
    endpoint_path = Column(String, nullable=False, unique=True)
    method = Column(String, default='POST')  # GET, POST, PUT, DELETE
    auth_config = Column(JSON)  # Authentication configuration
    headers_config = Column(JSON)  # Required/optional headers
    is_active = Column(Boolean, default=True)
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now())
    updated_at = Column(TIMESTAMP(timezone=True), server_default=func.now(), onupdate=func.now())


class ErrorLog(Base):
    __tablename__ = 'error_logs'
    id = Column(UUID(as_uuid=True), primary_key=True)
    error_type = Column(String, nullable=False)
    error_message = Column(Text)
    stack_trace = Column(Text)
    context = Column(JSON)  # Error context and metadata
    severity = Column(String, default='medium')  # low, medium, high, critical
    workflow_id = Column(UUID(as_uuid=True), ForeignKey('workflows.id'))
    run_id = Column(UUID(as_uuid=True), ForeignKey('workflow_runs.id'))
    node_id = Column(UUID(as_uuid=True), ForeignKey('nodes.id'))
    resolved = Column(Boolean, default=False)
    resolution_notes = Column(Text)
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now())
    resolved_at = Column(TIMESTAMP(timezone=True))
