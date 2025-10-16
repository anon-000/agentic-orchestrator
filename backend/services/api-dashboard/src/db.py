# FILE: services/api-dashboard/src/db.py
import os
import uuid
from typing import Dict, List, Optional, Any
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker, selectinload
from sqlalchemy import select, update, delete, and_, or_, func, desc
from sqlalchemy.dialects.postgresql import UUID
import json
from datetime import datetime

# Import models from local state module
from .state.models import (
    Workflow, Node, NodeConnection, WorkflowRun, NodeRun, 
    HumanTask, EventLog, Snapshot, ErrorLog, WebhookEndpoint
)

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql+asyncpg://orchestrator:orchestrator@postgres:5432/orchestrator")

engine = create_async_engine(DATABASE_URL, echo=False)
AsyncSessionLocal = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

# Workflow Management Functions
async def create_workflow(workflow_data: Dict[str, Any]) -> str:
    """Create a new workflow"""
    async with AsyncSessionLocal() as session:
        workflow_id = str(uuid.uuid4())
        workflow = Workflow(
            id=workflow_id,
            name=workflow_data['name'],
            description=workflow_data.get('description'),
            created_by=workflow_data.get('created_by', 'system'),
            status=workflow_data.get('status', 'draft'),
            tags=workflow_data.get('tags', []),
            variables=workflow_data.get('variables', {}),
            is_template=workflow_data.get('is_template', False)
        )
        session.add(workflow)
        await session.commit()
        return workflow_id

async def get_workflow(workflow_id: str) -> Optional[Dict[str, Any]]:
    """Get workflow with nodes and connections"""
    async with AsyncSessionLocal() as session:
        stmt = (
            select(Workflow)
            .options(
                selectinload(Workflow.nodes),
                selectinload(Workflow.connections)
            )
            .where(Workflow.id == uuid.UUID(workflow_id))
        )
        result = await session.execute(stmt)
        workflow = result.scalar_one_or_none()
        
        if not workflow:
            return None
        
        return {
            'id': str(workflow.id),
            'name': workflow.name,
            'description': workflow.description,
            'created_by': workflow.created_by,
            'status': workflow.status,
            'version': workflow.version,
            'is_template': workflow.is_template,
            'tags': workflow.tags,
            'variables': workflow.variables,
            'created_at': workflow.created_at.isoformat(),
            'updated_at': workflow.updated_at.isoformat(),
            'nodes': [
                {
                    'id': str(node.id),
                    'type': node.type,
                    'name': node.name,
                    'description': node.description,
                    'config': node.config,
                    'position': node.position,
                    'inputs': node.inputs,
                    'outputs': node.outputs,
                    'retry_config': node.retry_config,
                    'timeout_seconds': node.timeout_seconds,
                    'is_start_node': node.is_start_node,
                    'is_end_node': node.is_end_node,
                    'created_at': node.created_at.isoformat()
                }
                for node in workflow.nodes
            ],
            'connections': [
                {
                    'id': str(conn.id),
                    'from_node': str(conn.from_node),
                    'to_node': str(conn.to_node),
                    'condition': conn.condition,
                    'label': conn.label,
                    'created_at': conn.created_at.isoformat()
                }
                for conn in workflow.connections
            ]
        }

async def list_workflows(filters: Dict[str, Any] = None, limit: int = 100, offset: int = 0) -> List[Dict[str, Any]]:
    """List workflows with optional filtering"""
    async with AsyncSessionLocal() as session:
        stmt = select(Workflow)
        
        if filters:
            if 'status' in filters:
                stmt = stmt.where(Workflow.status == filters['status'])
            if 'tags' in filters:
                # Filter by tags (PostgreSQL array contains)
                stmt = stmt.where(Workflow.tags.op('&&')(filters['tags']))
        
        stmt = stmt.order_by(desc(Workflow.created_at)).limit(limit).offset(offset)
        result = await session.execute(stmt)
        workflows = result.scalars().all()
        
        return [
            {
                'id': str(wf.id),
                'name': wf.name,
                'description': wf.description,
                'status': wf.status,
                'version': wf.version,
                'is_template': wf.is_template,
                'tags': wf.tags,
                'created_at': wf.created_at.isoformat(),
                'updated_at': wf.updated_at.isoformat()
            }
            for wf in workflows
        ]

async def update_workflow(workflow_id: str, update_data: Dict[str, Any]) -> bool:
    """Update workflow"""
    async with AsyncSessionLocal() as session:
        stmt = (
            update(Workflow)
            .where(Workflow.id == uuid.UUID(workflow_id))
            .values(**update_data)
        )
        result = await session.execute(stmt)
        await session.commit()
        return result.rowcount > 0

async def delete_workflow(workflow_id: str) -> bool:
    """Delete workflow"""
    async with AsyncSessionLocal() as session:
        stmt = delete(Workflow).where(Workflow.id == uuid.UUID(workflow_id))
        result = await session.execute(stmt)
        await session.commit()
        return result.rowcount > 0

# Node Management Functions
async def create_node(node_data: Dict[str, Any]) -> str:
    """Create a new node"""
    async with AsyncSessionLocal() as session:
        node_id = str(uuid.uuid4())
        node = Node(
            id=node_id,
            workflow_id=uuid.UUID(node_data['workflow_id']),
            type=node_data['type'],
            name=node_data['name'],
            description=node_data.get('description'),
            config=node_data.get('config', {}),
            position=node_data.get('position', {'x': 0, 'y': 0}),
            inputs=node_data.get('inputs', {}),
            outputs=node_data.get('outputs', {}),
            retry_config=node_data.get('retry_config', {}),
            timeout_seconds=node_data.get('timeout_seconds', 300),
            is_start_node=node_data.get('is_start_node', False),
            is_end_node=node_data.get('is_end_node', False)
        )
        session.add(node)
        await session.commit()
        return node_id

async def get_node(node_id: str) -> Optional[Dict[str, Any]]:
    """Get node details"""
    async with AsyncSessionLocal() as session:
        stmt = select(Node).where(Node.id == uuid.UUID(node_id))
        result = await session.execute(stmt)
        node = result.scalar_one_or_none()
        
        if not node:
            return None
        
        return {
            'id': str(node.id),
            'workflow_id': str(node.workflow_id),
            'type': node.type,
            'name': node.name,
            'description': node.description,
            'config': node.config,
            'position': node.position,
            'inputs': node.inputs,
            'outputs': node.outputs,
            'retry_config': node.retry_config,
            'timeout_seconds': node.timeout_seconds,
            'is_start_node': node.is_start_node,
            'is_end_node': node.is_end_node,
            'created_at': node.created_at.isoformat(),
            'updated_at': node.updated_at.isoformat()
        }

async def update_node(node_id: str, update_data: Dict[str, Any]) -> bool:
    """Update node"""
    async with AsyncSessionLocal() as session:
        stmt = (
            update(Node)
            .where(Node.id == uuid.UUID(node_id))
            .values(**update_data)
        )
        result = await session.execute(stmt)
        await session.commit()
        return result.rowcount > 0

async def delete_node(node_id: str) -> bool:
    """Delete node"""
    async with AsyncSessionLocal() as session:
        stmt = delete(Node).where(Node.id == uuid.UUID(node_id))
        result = await session.execute(stmt)
        await session.commit()
        return result.rowcount > 0

# Connection Management Functions
async def create_connection(connection_data: Dict[str, Any]) -> str:
    """Create a connection between nodes"""
    async with AsyncSessionLocal() as session:
        connection_id = str(uuid.uuid4())
        connection = NodeConnection(
            id=connection_id,
            workflow_id=uuid.UUID(connection_data['workflow_id']),
            from_node=uuid.UUID(connection_data['from_node']),
            to_node=uuid.UUID(connection_data['to_node']),
            condition=connection_data.get('condition', {}),
            label=connection_data.get('label')
        )
        session.add(connection)
        await session.commit()
        return connection_id

async def get_connection(connection_id: str) -> Optional[Dict[str, Any]]:
    """Get connection details"""
    async with AsyncSessionLocal() as session:
        stmt = select(NodeConnection).where(NodeConnection.id == uuid.UUID(connection_id))
        result = await session.execute(stmt)
        connection = result.scalar_one_or_none()
        
        if not connection:
            return None
        
        return {
            'id': str(connection.id),
            'workflow_id': str(connection.workflow_id),
            'from_node': str(connection.from_node),
            'to_node': str(connection.to_node),
            'condition': connection.condition,
            'label': connection.label,
            'created_at': connection.created_at.isoformat()
        }

async def delete_connection(connection_id: str) -> bool:
    """Delete connection"""
    async with AsyncSessionLocal() as session:
        stmt = delete(NodeConnection).where(NodeConnection.id == uuid.UUID(connection_id))
        result = await session.execute(stmt)
        await session.commit()
        return result.rowcount > 0

async def create_workflow_connections(workflow_id: str) -> None:
    """Create node connections based on workflow definition"""
    async with AsyncSessionLocal() as session:
        # Get all nodes for the workflow
        nodes_stmt = select(Node).where(Node.workflow_id == uuid.UUID(workflow_id))
        nodes_result = await session.execute(nodes_stmt)
        nodes = nodes_result.scalars().all()
        
        # Create a mapping of node IDs to nodes for easier lookup
        node_map = {str(node.id): node for node in nodes}
        
        # Find conditional nodes and create connections based on their rules
        for node in nodes:
            if node.type == "conditional-node":
                config = node.config or {}
                rules = config.get("rules", [])
                
                # Create connections for each rule to its specific target node
                for rule in rules:
                    rule_id = rule.get("id")
                    if not rule_id:
                        continue
                    
                    rule_label = rule.get("label", "").lower()
                    target_node = None
                    
                    # Find the specific target node for this rule
                    if "enterprise" in rule_label:
                        # Find enterprise email node
                        for node_candidate in nodes:
                            if (node_candidate.id != node.id and 
                                "enterprise" in node_candidate.name.lower()):
                                target_node = node_candidate
                                break
                    elif "self" in rule_label:
                        # Find self-serve email node
                        for node_candidate in nodes:
                            if (node_candidate.id != node.id and 
                                "self" in node_candidate.name.lower()):
                                target_node = node_candidate
                                break
                    elif rule.get("default"):
                        # For fallback, connect to enterprise_email as default
                        for node_candidate in nodes:
                            if (node_candidate.id != node.id and 
                                node_candidate.name.lower() == "enterprise_email"):
                                target_node = node_candidate
                                break
                    
                    if target_node:
                        # Check if connection already exists for this rule_id (across all target nodes)
                        existing_stmt = (
                            select(NodeConnection)
                            .where(NodeConnection.from_node == node.id)
                        )
                        existing_result = await session.execute(existing_stmt)
                        existing_connections = existing_result.scalars().all()
                        
                        # Check if a connection with this rule_id already exists
                        rule_exists = False
                        for existing_conn in existing_connections:
                            if (existing_conn.condition and 
                                existing_conn.condition.get('type') == 'rule_match' and
                                existing_conn.condition.get('rule_id') == rule_id):
                                rule_exists = True
                                break
                        
                        if not rule_exists:
                            # Create connection with condition
                            connection = NodeConnection(
                                id=str(uuid.uuid4()),
                                workflow_id=uuid.UUID(workflow_id),
                                from_node=node.id,
                                to_node=target_node.id,
                                condition={
                                    "type": "rule_match",
                                    "rule_id": rule_id
                                },
                                label=f"{rule.get('label', rule_id)} -> {target_node.name}"
                            )
                            session.add(connection)
        
        await session.commit()

# Webhook Management Functions
async def create_webhook_endpoint(webhook_data: Dict[str, Any]) -> str:
    """Create webhook endpoint"""
    async with AsyncSessionLocal() as session:
        webhook_id = str(uuid.uuid4())
        webhook = WebhookEndpoint(
            id=webhook_id,
            workflow_id=uuid.UUID(webhook_data['workflow_id']),
            endpoint_path=webhook_data['endpoint_path'],
            method=webhook_data.get('method', 'POST'),
            auth_config=webhook_data.get('auth_config', {}),
            headers_config=webhook_data.get('headers_config', {}),
            is_active=webhook_data.get('is_active', True)
        )
        session.add(webhook)
        await session.commit()
        return webhook_id

async def get_webhook_endpoint(webhook_id: str) -> Optional[Dict[str, Any]]:
    """Get webhook endpoint details"""
    async with AsyncSessionLocal() as session:
        stmt = select(WebhookEndpoint).where(WebhookEndpoint.id == uuid.UUID(webhook_id))
        result = await session.execute(stmt)
        webhook = result.scalar_one_or_none()
        
        if not webhook:
            return None
        
        return {
            'id': str(webhook.id),
            'workflow_id': str(webhook.workflow_id),
            'endpoint_path': webhook.endpoint_path,
            'method': webhook.method,
            'auth_config': webhook.auth_config,
            'headers_config': webhook.headers_config,
            'is_active': webhook.is_active,
            'created_at': webhook.created_at.isoformat(),
            'updated_at': webhook.updated_at.isoformat()
        }

async def list_webhook_endpoints() -> List[Dict[str, Any]]:
    """List all webhook endpoints"""
    async with AsyncSessionLocal() as session:
        stmt = select(WebhookEndpoint).order_by(desc(WebhookEndpoint.created_at))
        result = await session.execute(stmt)
        webhooks = result.scalars().all()
        
        return [
            {
                'id': str(wh.id),
                'workflow_id': str(wh.workflow_id),
                'endpoint_path': wh.endpoint_path,
                'method': wh.method,
                'is_active': wh.is_active,
                'created_at': wh.created_at.isoformat()
            }
            for wh in webhooks
        ]

# Workflow Execution Functions
async def trigger_workflow(workflow_id: str, trigger_data: Dict[str, Any]) -> str:
    """Trigger workflow execution"""
    async with AsyncSessionLocal() as session:
        run_id = str(uuid.uuid4())
        run = WorkflowRun(
            id=run_id,
            workflow_id=uuid.UUID(workflow_id),
            status='running',
            external_ref=trigger_data.get('external_ref', f"run-{run_id}"),
            trigger_type=trigger_data.get('trigger_type', 'manual'),
            trigger_data=trigger_data,
            input_data=trigger_data.get('input_data', {}),
            current_state={
                'status': 'running',
                'input': trigger_data.get('input_data', {}),
                'history': [
                    {
                        'event': 'workflow.triggered',
                        'timestamp': datetime.utcnow().isoformat(),
                        'payload': trigger_data
                    }
                ]
            }
        )
        session.add(run)
        await session.commit()
        return run_id

async def pause_workflow(run_id: str) -> bool:
    """Pause workflow execution"""
    async with AsyncSessionLocal() as session:
        stmt = (
            update(WorkflowRun)
            .where(WorkflowRun.id == uuid.UUID(run_id))
            .values(status='paused')
        )
        result = await session.execute(stmt)
        await session.commit()
        return result.rowcount > 0

async def resume_workflow(run_id: str) -> bool:
    """Resume paused workflow execution"""
    async with AsyncSessionLocal() as session:
        stmt = (
            update(WorkflowRun)
            .where(WorkflowRun.id == uuid.UUID(run_id))
            .values(status='running')
        )
        result = await session.execute(stmt)
        await session.commit()
        return result.rowcount > 0

async def cancel_workflow(run_id: str) -> bool:
    """Cancel workflow execution"""
    async with AsyncSessionLocal() as session:
        stmt = (
            update(WorkflowRun)
            .where(WorkflowRun.id == uuid.UUID(run_id))
            .values(status='cancelled')
        )
        result = await session.execute(stmt)
        await session.commit()
        return result.rowcount > 0

# Workflow Template Functions (TODO: Implement when WorkflowTemplate model is added)
async def create_workflow_template(template_data: Dict[str, Any]) -> str:
    """Create workflow template - NOT IMPLEMENTED"""
    raise NotImplementedError("WorkflowTemplate model not yet implemented")

async def list_workflow_templates(filters: Dict[str, Any] = None) -> List[Dict[str, Any]]:
    """List workflow templates - NOT IMPLEMENTED"""
    raise NotImplementedError("WorkflowTemplate model not yet implemented")

async def get_workflow_template(template_id: str) -> Optional[Dict[str, Any]]:
    """Get workflow template - NOT IMPLEMENTED"""
    raise NotImplementedError("WorkflowTemplate model not yet implemented")

# Execution History Functions
async def get_workflow_execution_history(run_id: str) -> List[Dict[str, Any]]:
    """Get workflow execution history"""
    async with AsyncSessionLocal() as session:
        stmt = (
            select(EventLog)
            .where(EventLog.run_id == uuid.UUID(run_id))
            .order_by(EventLog.created_at)
        )
        result = await session.execute(stmt)
        events = result.scalars().all()
        
        return [
            {
                'id': str(event.id),
                'event_type': event.event_type,
                'topic': event.topic,
                'payload': event.payload,
                'meta': event.meta,
                'created_at': event.created_at.isoformat()
            }
            for event in events
        ]

async def get_node_execution_details(node_id: str) -> List[Dict[str, Any]]:
    """Get node execution details"""
    async with AsyncSessionLocal() as session:
        stmt = (
            select(NodeRun)
            .where(NodeRun.node_id == uuid.UUID(node_id))
            .order_by(desc(NodeRun.created_at))
        )
        result = await session.execute(stmt)
        runs = result.scalars().all()
        
        return [
            {
                'id': str(run.id),
                'run_id': str(run.run_id),
                'status': run.status,
                'input_data': run.input_data,
                'output_data': run.output_data,
                'error_message': run.error_message,
                'retry_count': run.retry_count,
                'execution_time_ms': run.execution_time_ms,
                'started_at': run.started_at.isoformat() if run.started_at else None,
                'completed_at': run.completed_at.isoformat() if run.completed_at else None,
                'created_at': run.created_at.isoformat()
            }
            for run in runs
        ]

# Existing functions (keeping for backward compatibility)
async def fetch_runs(limit: int = 100) -> List[Dict[str, Any]]:
    """Fetch workflow runs"""
    async with AsyncSessionLocal() as session:
        stmt = (
            select(WorkflowRun)
            .order_by(desc(WorkflowRun.created_at))
            .limit(limit)
        )
        result = await session.execute(stmt)
        runs = result.scalars().all()
        
        return [
            {
                'id': str(run.id),
                'workflow_id': str(run.workflow_id),
                'status': run.status,
                'external_ref': run.external_ref,
                'trigger_type': run.trigger_type,
                'created_at': run.created_at.isoformat(),
                'updated_at': run.updated_at.isoformat()
            }
            for run in runs
        ]

async def fetch_run_details(run_id: str) -> Dict[str, Any]:
    """Fetch detailed run information"""
    async with AsyncSessionLocal() as session:
        # Get run details
        run_stmt = select(WorkflowRun).where(WorkflowRun.id == uuid.UUID(run_id))
        run_result = await session.execute(run_stmt)
        run = run_result.scalar_one_or_none()
        
        if not run:
            return {'run': None, 'node_runs': [], 'human_tasks': []}
        
        # Get node runs
        node_runs_stmt = (
            select(NodeRun)
            .where(NodeRun.run_id == uuid.UUID(run_id))
            .order_by(NodeRun.created_at)
        )
        node_runs_result = await session.execute(node_runs_stmt)
        node_runs = node_runs_result.scalars().all()
        
        # Get human tasks
        human_tasks_stmt = (
            select(HumanTask)
            .where(HumanTask.run_id == uuid.UUID(run_id))
            .order_by(HumanTask.created_at)
        )
        human_tasks_result = await session.execute(human_tasks_stmt)
        human_tasks = human_tasks_result.scalars().all()
        
        return {
            'run': {
                'id': str(run.id),
                'workflow_id': str(run.workflow_id),
                'status': run.status,
                'external_ref': run.external_ref,
                'trigger_type': run.trigger_type,
                'input_data': run.input_data,
                'current_state': run.current_state,
                'error_message': run.error_message,
                'retry_count': run.retry_count,
                'created_at': run.created_at.isoformat(),
                'updated_at': run.updated_at.isoformat()
            },
            'node_runs': [
                {
                    'id': str(nr.id),
                    'node_id': str(nr.node_id),
                    'status': nr.status,
                    'input_data': nr.input_data,
                    'output_data': nr.output_data,
                    'error_message': nr.error_message,
                    'retry_count': nr.retry_count,
                    'execution_time_ms': nr.execution_time_ms,
                    'started_at': nr.started_at.isoformat() if nr.started_at else None,
                    'completed_at': nr.completed_at.isoformat() if nr.completed_at else None,
                    'created_at': nr.created_at.isoformat()
                }
                for nr in node_runs
            ],
            'human_tasks': [
                {
                    'id': str(ht.id),
                    'node_run_id': str(ht.node_run_id),
                    'task_type': ht.task_type,
                    'assigned_to': ht.assigned_to,
                    'title': ht.title,
                    'description': ht.description,
                    'prompt': ht.prompt,
                    'response': ht.response,
                    'status': ht.status,
                    'priority': ht.priority,
                    'due_at': ht.due_at.isoformat() if ht.due_at else None,
                    'created_at': ht.created_at.isoformat(),
                    'completed_at': ht.completed_at.isoformat() if ht.completed_at else None
                }
                for ht in human_tasks
            ]
        }

async def fetch_pending_human_tasks(limit: int = 100) -> List[Dict[str, Any]]:
    """Fetch pending human tasks"""
    async with AsyncSessionLocal() as session:
        stmt = (
            select(HumanTask)
            .where(HumanTask.status.in_(['pending', 'in_progress']))
            .order_by(HumanTask.created_at)
            .limit(limit)
        )
        result = await session.execute(stmt)
        tasks = result.scalars().all()
        
        return [
            {
                'id': str(task.id),
                'run_id': str(task.run_id),
                'node_run_id': str(task.node_run_id),
                'task_type': task.task_type,
                'assigned_to': task.assigned_to,
                'title': task.title,
                'description': task.description,
                'prompt': task.prompt,
                'status': task.status,
                'priority': task.priority,
                'due_at': task.due_at.isoformat() if task.due_at else None,
                'created_at': task.created_at.isoformat()
            }
            for task in tasks
        ]

async def complete_human_task(task_id: str, response_data: Dict[str, Any]) -> bool:
    """Complete human task"""
    async with AsyncSessionLocal() as session:
        stmt = (
            update(HumanTask)
            .where(HumanTask.id == uuid.UUID(task_id))
            .values(
                response=response_data,
                status='completed',
                completed_at=func.now()
            )
        )
        result = await session.execute(stmt)
        await session.commit()
        return result.rowcount > 0

# Workflow Save Functions
async def save_workflow_nodes_and_connections(workflow_data: Dict[str, Any]) -> Dict[str, Any]:
    """Save workflow with nodes and connections, handling upserts (existing workflow only)"""
    async with AsyncSessionLocal() as session:
        workflow_id = workflow_data['workflow_id']  # Required for existing workflow
        workflow_name = workflow_data['name']
        workflow_description = workflow_data.get('description')
        workflow_status = workflow_data.get('status', 'draft')
        nodes_data = workflow_data['nodes']
        connections_data = workflow_data['connections']
        
        nodes_created = 0
        nodes_updated = 0
        connections_created = 0
        connections_updated = 0
        
        # Update existing workflow metadata
        stmt = (
            update(Workflow)
            .where(Workflow.id == uuid.UUID(workflow_id))
            .values(
                name=workflow_name,
                description=workflow_description,
                status=workflow_status,
                updated_at=func.now()
            )
        )
        await session.execute(stmt)
        
        # Process nodes
        for node_data in nodes_data:
            node_id = node_data.get('id')
            node_type = node_data['type']
            node_name = node_data['name']
            node_config = node_data.get('config', {})
            node_position = node_data.get('position', {'x': 0, 'y': 0})
            
            # Check if this is an existing node (has valid UUID) or new node
            is_existing_node = False
            if node_id and node_id != 'null' and node_id != '':
                try:
                    # Try to parse as UUID to validate
                    uuid.UUID(node_id)
                    is_existing_node = True
                except (ValueError, TypeError):
                    # Not a valid UUID, treat as new node
                    is_existing_node = False
            
            if is_existing_node:
                # Check if node exists in database
                existing_node_stmt = select(Node).where(Node.id == uuid.UUID(node_id))
                existing_node_result = await session.execute(existing_node_stmt)
                existing_node = existing_node_result.scalar_one_or_none()
                
                if existing_node:
                    # Update existing node
                    update_stmt = (
                        update(Node)
                        .where(Node.id == uuid.UUID(node_id))
                        .values(
                            type=node_type,
                            name=node_name,
                            config=node_config,
                            position=node_position,
                            updated_at=func.now()
                        )
                    )
                    await session.execute(update_stmt)
                    nodes_updated += 1
                else:
                    # Node ID provided but doesn't exist in DB - create new with provided ID
                    node = Node(
                        id=node_id,
                        workflow_id=uuid.UUID(workflow_id),
                        type=node_type,
                        name=node_name,
                        config=node_config,
                        position=node_position
                    )
                    session.add(node)
                    nodes_created += 1
            else:
                # Create new node with generated ID
                node_id = uuid.uuid4()  # Generate UUID object, not string
                node = Node(
                    id=node_id,
                    workflow_id=uuid.UUID(workflow_id),
                    type=node_type,
                    name=node_name,
                    config=node_config,
                    position=node_position
                )
                session.add(node)
                nodes_created += 1
        
        # Process connections
        for connection_data in connections_data:
            connection_id = connection_data.get('id')
            from_node_id = connection_data.get('from_node')
            to_node_id = connection_data.get('to_node')
            condition = connection_data.get('condition', {})
            label = connection_data.get('label')
            
            # Check if this is an existing connection (has valid UUID) or new connection
            is_existing_connection = False
            if connection_id and connection_id != 'null' and connection_id != '':
                try:
                    # Try to parse as UUID to validate
                    uuid.UUID(connection_id)
                    is_existing_connection = True
                except (ValueError, TypeError):
                    # Not a valid UUID, treat as new connection
                    is_existing_connection = False
            
            if is_existing_connection:
                # Check if connection exists in database
                existing_conn_stmt = select(NodeConnection).where(NodeConnection.id == uuid.UUID(connection_id))
                existing_conn_result = await session.execute(existing_conn_stmt)
                existing_conn = existing_conn_result.scalar_one_or_none()
                
                if existing_conn:
                    # Update existing connection
                    update_stmt = (
                        update(NodeConnection)
                        .where(NodeConnection.id == uuid.UUID(connection_id))
                        .values(
                            from_node=uuid.UUID(from_node_id) if from_node_id else None,
                            to_node=uuid.UUID(to_node_id) if to_node_id else None,
                            condition=condition,
                            label=label
                        )
                    )
                    await session.execute(update_stmt)
                    connections_updated += 1
                else:
                    # Connection ID provided but doesn't exist in DB - create new with provided ID
                    connection = NodeConnection(
                        id=connection_id,
                        workflow_id=uuid.UUID(workflow_id),
                        from_node=uuid.UUID(from_node_id) if from_node_id else None,
                        to_node=uuid.UUID(to_node_id) if to_node_id else None,
                        condition=condition,
                        label=label
                    )
                    session.add(connection)
                    connections_created += 1
            else:
                # Create new connection with generated ID
                connection_id = uuid.uuid4()  # Generate UUID object, not string
                connection = NodeConnection(
                    id=connection_id,
                    workflow_id=uuid.UUID(workflow_id),
                    from_node=uuid.UUID(from_node_id) if from_node_id else None,
                    to_node=uuid.UUID(to_node_id) if to_node_id else None,
                    condition=condition,
                    label=label
                )
                session.add(connection)
                connections_created += 1
        
        await session.commit()
        
        return {
            'workflow_id': workflow_id,
            'nodes_created': nodes_created,
            'nodes_updated': nodes_updated,
            'connections_created': connections_created,
            'connections_updated': connections_updated,
            'message': f'Workflow saved successfully. Created {nodes_created} nodes, updated {nodes_updated} nodes, created {connections_created} connections, updated {connections_updated} connections.'
        }