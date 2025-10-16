# FILE: services/api-dashboard/src/main.py
from dotenv import load_dotenv
from .kafka_producer import producer
from .db import (
    fetch_runs, fetch_run_details, fetch_pending_human_tasks, complete_human_task,
    create_workflow, get_workflow, list_workflows, update_workflow, delete_workflow,
    create_node, get_node, update_node, delete_node,
    create_connection, get_connection, delete_connection,
    create_webhook_endpoint, get_webhook_endpoint, list_webhook_endpoints,
    trigger_workflow, pause_workflow, resume_workflow, cancel_workflow,
    get_workflow_execution_history, get_node_execution_details,
    create_workflow_template, list_workflow_templates, get_workflow_template,
    create_workflow_connections, save_workflow_nodes_and_connections
)
from fastapi import FastAPI, HTTPException, Depends, Query, Path, Body
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
import asyncio
import uuid
from datetime import datetime

load_dotenv()

app = FastAPI(title="Agentic Orchestrator API", version="1.0.0")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Pydantic Models
class WorkflowSaveRequest(BaseModel):
    """Request model for saving workflow nodes and connections"""
    name: str
    description: Optional[str] = None
    status: str = "draft"
    nodes: List[Dict[str, Any]]
    connections: List[Dict[str, Any]]

class WorkflowSaveResponse(BaseModel):
    """Response model for workflow save operation"""
    workflow_id: str
    nodes_created: int
    nodes_updated: int
    connections_created: int
    connections_updated: int
    message: str

class AgenticNodeConfig(BaseModel):
    """Configuration for agentic nodes"""
    instructions: str = Field(..., description="Instructions for the LLM agent")
    model: str = Field(default="qwen2:7b", description="LLM model to use")
    temperature: float = Field(default=0.7, ge=0.0, le=2.0, description="LLM temperature")
    max_tokens: int = Field(default=1000, ge=1, le=4000, description="Maximum tokens for LLM response")
    confidence_threshold: float = Field(default=0.7, ge=0.0, le=1.0, description="Minimum confidence for auto-execution")
    human_review_required: bool = Field(default=False, description="Always require human review")
    max_loops: int = Field(default=10, ge=1, le=100, description="Maximum number of loops allowed")

class HybridWorkflowCreate(BaseModel):
    """Create a hybrid workflow with agentic capabilities"""
    name: str = Field(..., description="Workflow name")
    description: Optional[str] = Field(None, description="Workflow description")
    execution_mode: str = Field(default="hybrid", description="Execution mode: dag, agentic, or hybrid")
    tags: Optional[List[str]] = Field(default=[], description="Workflow tags")
    variables: Optional[Dict[str, Any]] = Field(default={}, description="Input/output variables")
    agentic_config: Optional[Dict[str, Any]] = Field(default={}, description="Global agentic configuration")

class WorkflowCreate(BaseModel):
    name: str = Field(..., description="Workflow name")
    description: Optional[str] = Field(None, description="Workflow description")
    tags: Optional[List[str]] = Field(default=[], description="Workflow tags")
    variables: Optional[Dict[str, Any]] = Field(default={}, description="Input/output variables")
    is_template: bool = Field(default=False, description="Is this a template")

class WorkflowUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    tags: Optional[List[str]] = None
    variables: Optional[Dict[str, Any]] = None
    status: Optional[str] = None  # draft, published, archived

class NodeCreate(BaseModel):
    workflow_id: str = Field(..., description="Workflow ID")
    type: str = Field(..., description="Node type")
    name: str = Field(..., description="Node name")
    description: Optional[str] = Field(None, description="Node description")
    config: Optional[Dict[str, Any]] = Field(default={}, description="Node configuration")
    position: Optional[Dict[str, float]] = Field(default={"x": 0, "y": 0}, description="UI position")
    inputs: Optional[Dict[str, Any]] = Field(default={}, description="Input schema")
    outputs: Optional[Dict[str, Any]] = Field(default={}, description="Output schema")
    retry_config: Optional[Dict[str, Any]] = Field(default={}, description="Retry configuration")
    timeout_seconds: int = Field(default=300, description="Timeout in seconds")
    is_start_node: bool = Field(default=False, description="Is this a start node")
    is_end_node: bool = Field(default=False, description="Is this an end node")

class NodeUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    config: Optional[Dict[str, Any]] = None
    position: Optional[Dict[str, float]] = None
    inputs: Optional[Dict[str, Any]] = None
    outputs: Optional[Dict[str, Any]] = None
    retry_config: Optional[Dict[str, Any]] = None
    timeout_seconds: Optional[int] = None
    is_start_node: Optional[bool] = None
    is_end_node: Optional[bool] = None

class ConnectionCreate(BaseModel):
    workflow_id: str = Field(..., description="Workflow ID")
    from_node: str = Field(..., description="Source node ID")
    to_node: str = Field(..., description="Target node ID")
    condition: Optional[Dict[str, Any]] = Field(default={}, description="Conditional logic")
    label: Optional[str] = Field(None, description="Connection label")

class WebhookEndpointCreate(BaseModel):
    workflow_id: str = Field(..., description="Workflow ID")
    endpoint_path: str = Field(..., description="Endpoint path")
    method: str = Field(default="POST", description="HTTP method")
    auth_config: Optional[Dict[str, Any]] = Field(default={}, description="Authentication config")
    headers_config: Optional[Dict[str, Any]] = Field(default={}, description="Headers config")

class WorkflowTrigger(BaseModel):
    workflow_id: str = Field(..., description="Workflow ID")
    input_data: Optional[Dict[str, Any]] = Field(default={}, description="Input data")
    trigger_type: str = Field(default="manual", description="Trigger type")
    external_ref: Optional[str] = Field(None, description="External reference")

class HumanTaskResponse(BaseModel):
    task_id: str = Field(..., description="Task ID")
    response: Dict[str, Any] = Field(..., description="Human response")
    notes: Optional[str] = Field(None, description="Additional notes")

class WorkflowTemplateCreate(BaseModel):
    name: str = Field(..., description="Template name")
    description: Optional[str] = Field(None, description="Template description")
    category: Optional[str] = Field(None, description="Template category")
    template_data: Dict[str, Any] = Field(..., description="Template data")
    variables: Optional[Dict[str, Any]] = Field(default={}, description="Template variables")
    is_public: bool = Field(default=False, description="Is public template")

@app.on_event('startup')
async def startup():
    await producer.start()

@app.on_event('shutdown')
async def shutdown():
    await producer.stop()

@app.get('/health')
async def health():
    return {'status': 'ok', 'timestamp': datetime.utcnow().isoformat()}

# Workflow Management APIs
@app.post('/workflows', response_model=Dict[str, str])
async def create_workflow_endpoint(workflow: WorkflowCreate):
    """Create a new workflow"""
    try:
        workflow_id = await create_workflow(workflow.dict())
        return {'workflow_id': workflow_id, 'status': 'created'}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get('/workflows')
async def list_workflows_endpoint(
    status: Optional[str] = Query(None, description="Filter by status"),
    tags: Optional[str] = Query(None, description="Filter by tags (comma-separated)"),
    limit: int = Query(100, description="Number of workflows to return"),
    offset: int = Query(0, description="Number of workflows to skip")
):
    """List workflows with optional filtering"""
    try:
        filters = {}
        if status:
            filters['status'] = status
        if tags:
            filters['tags'] = tags.split(',')
        
        workflows = await list_workflows(filters=filters, limit=limit, offset=offset)
        return {'workflows': workflows, 'count': len(workflows)}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get('/workflows/{workflow_id}')
async def get_workflow_endpoint(workflow_id: str = Path(..., description="Workflow ID")):
    """Get workflow details including nodes and connections"""
    try:
        workflow = await get_workflow(workflow_id)
        if not workflow:
            raise HTTPException(status_code=404, detail="Workflow not found")
        return workflow
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.put('/workflows/{workflow_id}')
async def update_workflow_endpoint(
    workflow_id: str = Path(..., description="Workflow ID"),
    workflow: WorkflowUpdate = None
):
    """Update workflow"""
    try:
        result = await update_workflow(workflow_id, workflow.dict(exclude_unset=True))
        if not result:
            raise HTTPException(status_code=404, detail="Workflow not found")
        return {'status': 'updated'}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.delete('/workflows/{workflow_id}')
async def delete_workflow_endpoint(workflow_id: str = Path(..., description="Workflow ID")):
    """Delete workflow"""
    try:
        result = await delete_workflow(workflow_id)
        if not result:
            raise HTTPException(status_code=404, detail="Workflow not found")
        return {'status': 'deleted'}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post('/workflows/{workflow_id}/save', response_model=WorkflowSaveResponse)
async def save_workflow_endpoint(
    workflow_id: str = Path(..., description="Workflow ID"),
    workflow_data: WorkflowSaveRequest = Body(...)
):
    """Save workflow with nodes and connections (updates existing workflow only)"""
    try:
        # Verify workflow exists
        existing_workflow = await get_workflow(workflow_id)
        if not existing_workflow:
            raise HTTPException(status_code=404, detail="Workflow not found")
        
        # Add workflow_id to the data
        save_data = workflow_data.dict()
        save_data['workflow_id'] = workflow_id
        
        result = await save_workflow_nodes_and_connections(save_data)
        return WorkflowSaveResponse(**result)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

# Node Management APIs
@app.post('/workflows/{workflow_id}/nodes', response_model=Dict[str, str])
async def create_node_endpoint(
    workflow_id: str = Path(..., description="Workflow ID"),
    node: NodeCreate = None
):
    """Create a new node in a workflow"""
    try:
        node_data = node.dict()
        node_data['workflow_id'] = workflow_id
        node_id = await create_node(node_data)
        return {'node_id': node_id, 'status': 'created'}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get('/workflows/{workflow_id}/nodes')
async def list_nodes_endpoint(workflow_id: str = Path(..., description="Workflow ID")):
    """List all nodes in a workflow"""
    try:
        workflow = await get_workflow(workflow_id)
        if not workflow:
            raise HTTPException(status_code=404, detail="Workflow not found")
        return {'nodes': workflow.get('nodes', [])}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get('/nodes/{node_id}')
async def get_node_endpoint(node_id: str = Path(..., description="Node ID")):
    """Get node details"""
    try:
        node = await get_node(node_id)
        if not node:
            raise HTTPException(status_code=404, detail="Node not found")
        return node
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.put('/nodes/{node_id}')
async def update_node_endpoint(
    node_id: str = Path(..., description="Node ID"),
    node: NodeUpdate = None
):
    """Update node"""
    try:
        result = await update_node(node_id, node.dict(exclude_unset=True))
        if not result:
            raise HTTPException(status_code=404, detail="Node not found")
        return {'status': 'updated'}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.delete('/nodes/{node_id}')
async def delete_node_endpoint(node_id: str = Path(..., description="Node ID")):
    """Delete node"""
    try:
        result = await delete_node(node_id)
        if not result:
            raise HTTPException(status_code=404, detail="Node not found")
        return {'status': 'deleted'}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

# Connection Management APIs
@app.post('/workflows/{workflow_id}/connections', response_model=Dict[str, str])
async def create_connection_endpoint(
    workflow_id: str = Path(..., description="Workflow ID"),
    connection: ConnectionCreate = None
):
    """Create a connection between nodes"""
    try:
        connection_data = connection.dict()
        connection_data['workflow_id'] = workflow_id
        connection_id = await create_connection(connection_data)
        return {'connection_id': connection_id, 'status': 'created'}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get('/workflows/{workflow_id}/connections')
async def list_connections_endpoint(workflow_id: str = Path(..., description="Workflow ID")):
    """List all connections in a workflow"""
    try:
        workflow = await get_workflow(workflow_id)
        if not workflow:
            raise HTTPException(status_code=404, detail="Workflow not found")
        return {'connections': workflow.get('connections', [])}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.delete('/connections/{connection_id}')
async def delete_connection_endpoint(connection_id: str = Path(..., description="Connection ID")):
    """Delete connection"""
    try:
        result = await delete_connection(connection_id)
        if not result:
            raise HTTPException(status_code=404, detail="Connection not found")
        return {'status': 'deleted'}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

# Agentic Workflow APIs
@app.post('/workflows/hybrid', response_model=Dict[str, str])
async def create_hybrid_workflow_endpoint(workflow: HybridWorkflowCreate):
    """Create a hybrid workflow with agentic capabilities"""
    try:
        workflow_data = workflow.dict()
        workflow_data['spec'] = {
            'execution_mode': workflow_data.pop('execution_mode'),
            'agentic_config': workflow_data.pop('agentic_config', {}),
            'version': '1.0',
            'created_at': datetime.now().isoformat()
        }
        workflow_id = await create_workflow(workflow_data)
        return {'workflow_id': workflow_id, 'status': 'created', 'type': 'hybrid'}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post('/workflows/{workflow_id}/nodes/agentic', response_model=Dict[str, str])
async def create_agentic_node_endpoint(
    workflow_id: str = Path(..., description="Workflow ID"),
    node_data: dict = Body(..., description="Agentic node data")
):
    """Create an agentic node in a workflow"""
    try:
        node_data = {
            'workflow_id': workflow_id,
            'type': 'agentic-worker',
            'name': name,
            'description': description,
            'config': config.dict(),
            'position': position,
            'inputs': {
                'input_data': 'object',
                'current_state': 'object',
                'conversation_history': 'array',
                'previous_decisions': 'array'
            },
            'outputs': {
                'decision': 'object',
                'action': 'string',
                'confidence': 'number',
                'reasoning': 'string',
                'next_nodes': 'array',
                'should_loop': 'boolean',
                'human_review_required': 'boolean'
            },
            'is_start_node': is_start_node,
            'is_end_node': is_end_node,
            'timeout_seconds': 300
        }
        node_id = await create_node(node_data)
        return {'node_id': node_id, 'status': 'created', 'type': 'agentic-worker'}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get('/workflows/{workflow_id}/agentic-context')
async def get_agentic_context_endpoint(workflow_id: str = Path(..., description="Workflow ID")):
    """Get agentic context for a workflow run"""
    try:
        # This would typically get the current agentic context from a running workflow
        # For now, return a placeholder structure
        return {
            'workflow_id': workflow_id,
            'agentic_context': {
                'conversation_history': [],
                'previous_decisions': [],
                'current_node': None,
                'execution_path': [],
                'loop_count': 0,
                'max_loops': 10
            }
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post('/workflows/{workflow_id}/trigger-agentic')
async def trigger_agentic_workflow_endpoint(
    workflow_id: str = Path(..., description="Workflow ID"),
    trigger: WorkflowTrigger = None
):
    """Trigger an agentic workflow execution"""
    try:
        trigger_data = {
            'workflow_id': workflow_id,
            'input': trigger.input_data,
            'trigger_type': trigger.trigger_type,
            'external_ref': trigger.external_ref or f"agentic-{uuid.uuid4()}"
        }
        
        # Send trigger event to Kafka
        await producer.emit("workflow.triggered", workflow_id, trigger_data)
        
        return {
            'status': 'triggered',
            'workflow_id': workflow_id,
            'external_ref': trigger_data['external_ref'],
            'message': 'Agentic workflow execution started'
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get('/workflows/{workflow_id}/agentic-decisions')
async def get_agentic_decisions_endpoint(
    workflow_id: str = Path(..., description="Workflow ID"),
    run_id: Optional[str] = Query(None, description="Specific run ID")
):
    """Get agentic decisions for a workflow or specific run"""
    try:
        # This would query the database for agentic decisions
        # For now, return a placeholder
        return {
            'workflow_id': workflow_id,
            'run_id': run_id,
            'decisions': [],
            'message': 'Agentic decisions will be available here'
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

# Workflow Execution APIs
@app.post('/workflows/{workflow_id}/trigger')
async def trigger_workflow_endpoint(
    workflow_id: str = Path(..., description="Workflow ID"),
    trigger: WorkflowTrigger = None
):
    """Trigger workflow execution"""
    try:
        trigger_data = trigger.dict()
        trigger_data['workflow_id'] = workflow_id
        
        # Emit workflow triggered event
        event = {
            'type': 'workflow.triggered',
            'workflow_id': workflow_id,
            'payload': trigger_data
        }
        await producer.emit('workflow.triggered', key=workflow_id, value=event)
        
        return {'status': 'triggered', 'workflow_id': workflow_id}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post('/workflows/{workflow_id}/publish')
async def publish_workflow_endpoint(workflow_id: str = Path(..., description="Workflow ID")):
    """Publish workflow (make it executable)"""
    try:
        # First, create node connections based on workflow definition
        await create_workflow_connections(workflow_id)
        
        # Then publish the workflow
        result = await update_workflow(workflow_id, {'status': 'published'})
        if not result:
            raise HTTPException(status_code=404, detail="Workflow not found")
        return {'status': 'published'}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post('/runs/{run_id}/pause')
async def pause_workflow_endpoint(run_id: str = Path(..., description="Run ID")):
    """Pause workflow execution"""
    try:
        result = await pause_workflow(run_id)
        if not result:
            raise HTTPException(status_code=404, detail="Run not found")
        return {'status': 'paused'}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post('/runs/{run_id}/resume')
async def resume_workflow_endpoint(run_id: str = Path(..., description="Run ID")):
    """Resume paused workflow execution"""
    try:
        result = await resume_workflow(run_id)
        if not result:
            raise HTTPException(status_code=404, detail="Run not found")
        return {'status': 'resumed'}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post('/runs/{run_id}/cancel')
async def cancel_workflow_endpoint(run_id: str = Path(..., description="Run ID")):
    """Cancel workflow execution"""
    try:
        result = await cancel_workflow(run_id)
        if not result:
            raise HTTPException(status_code=404, detail="Run not found")
        return {'status': 'cancelled'}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

# Webhook Management APIs
@app.post('/webhooks', response_model=Dict[str, str])
async def create_webhook_endpoint(webhook: WebhookEndpointCreate):
    """Create webhook endpoint"""
    try:
        webhook_id = await create_webhook_endpoint(webhook.dict())
        return {'webhook_id': webhook_id, 'status': 'created'}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get('/webhooks')
async def list_webhooks_endpoint():
    """List all webhook endpoints"""
    try:
        webhooks = await list_webhook_endpoints()
        return {'webhooks': webhooks}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get('/webhooks/{webhook_id}')
async def get_webhook_endpoint_detail(webhook_id: str = Path(..., description="Webhook ID")):
    """Get webhook endpoint details"""
    try:
        webhook = await get_webhook_endpoint(webhook_id)
        if not webhook:
            raise HTTPException(status_code=404, detail="Webhook not found")
        return webhook
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

# Human Task APIs
@app.get('/human-tasks')
async def human_tasks_endpoint(limit: int = Query(100, description="Number of tasks to return")):
    """Get pending human tasks"""
    try:
        tasks = await fetch_pending_human_tasks(limit)
        return {'tasks': tasks}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post('/human-tasks/{task_id}/complete')
async def complete_task_endpoint(
    task_id: str = Path(..., description="Task ID"),
    response: HumanTaskResponse = None
):
    """Complete human task"""
    try:
        await complete_human_task(task_id, response.response)
        
        # Emit human task completed event
        event = {
            'type': 'human.task.completed',
            'taskId': task_id,
            'payload': {
                'response': response.response,
                'notes': response.notes
            }
        }
        await producer.emit('human.task.completed', key=task_id, value=event)
        
        return {'status': 'completed'}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

# Workflow Templates APIs
@app.post('/templates', response_model=Dict[str, str])
async def create_template_endpoint(template: WorkflowTemplateCreate):
    """Create workflow template"""
    try:
        template_id = await create_workflow_template(template.dict())
        return {'template_id': template_id, 'status': 'created'}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get('/templates')
async def list_templates_endpoint(
    category: Optional[str] = Query(None, description="Filter by category"),
    is_public: Optional[bool] = Query(None, description="Filter by public status")
):
    """List workflow templates"""
    try:
        filters = {}
        if category:
            filters['category'] = category
        if is_public is not None:
            filters['is_public'] = is_public
        
        templates = await list_workflow_templates(filters=filters)
        return {'templates': templates}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get('/templates/{template_id}')
async def get_template_endpoint(template_id: str = Path(..., description="Template ID")):
    """Get workflow template"""
    try:
        template = await get_workflow_template(template_id)
        if not template:
            raise HTTPException(status_code=404, detail="Template not found")
        return template
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

# Execution History and Observability APIs
@app.get('/runs')
async def runs_endpoint(limit: int = Query(100, description="Number of runs to return")):
    """Get workflow runs"""
    try:
        runs = await fetch_runs(limit)
        return {'runs': runs}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get('/runs/{run_id}')
async def run_details_endpoint(run_id: str = Path(..., description="Run ID")):
    """Get run details"""
    try:
        details = await fetch_run_details(run_id)
        if not details['run']:
            raise HTTPException(status_code=404, detail='Run not found')
        return details
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get('/runs/{run_id}/history')
async def get_execution_history_endpoint(run_id: str = Path(..., description="Run ID")):
    """Get workflow execution history"""
    try:
        history = await get_workflow_execution_history(run_id)
        return {'history': history}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get('/nodes/{node_id}/executions')
async def get_node_executions_endpoint(node_id: str = Path(..., description="Node ID")):
    """Get node execution details"""
    try:
        executions = await get_node_execution_details(node_id)
        return {'executions': executions}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

# Business-specific endpoints (moved from orchestrator)
@app.post('/leads')
async def submit_lead(payload: dict = Body(...)):
    """Submit a lead for processing"""
    try:
        lead_id = payload.get('lead_id') or str(uuid.uuid4())
        payload.setdefault('lead_id', lead_id)
        
        # Trigger workflow via orchestrator
        workflow_response = await trigger_workflow(
            workflow_id="9f7f5b1c-63a1-44d6-a9d4-70906cbab768",  # Sales discovery workflow
            input_data=payload,
            trigger_type="manual",
            external_ref=lead_id
        )
        
        return {'lead_id': lead_id, 'status': 'queued', 'workflow_run_id': workflow_response.get('run_id')}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post('/leads/{lead_id}/events')
async def lead_event(lead_id: str, payload: dict = Body(...)):
    """Handle lead events"""
    try:
        event_type = payload.get('type')
        if event_type not in ['user.booked_meeting', 'user.responded', 'user.cancelled']:
            raise HTTPException(status_code=400, detail='unsupported event type')

        event_payload = payload.get('payload') or {}
        event_payload['lead_id'] = lead_id
        
        # Trigger workflow event
        workflow_response = await trigger_workflow(
            workflow_id="9f7f5b1c-63a1-44d6-a9d4-70906cbab768",
            input_data=event_payload,
            trigger_type="event",
            external_ref=lead_id
        )
        
        return {'status': 'accepted', 'workflow_run_id': workflow_response.get('run_id')}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post('/support-tickets')
async def submit_support_ticket(payload: dict = Body(...)):
    """Submit a support ticket for processing"""
    try:
        ticket_id = payload.get('ticket_id') or str(uuid.uuid4())
        payload.setdefault('ticket_id', ticket_id)
        
        # Trigger workflow via orchestrator
        workflow_response = await trigger_workflow(
            workflow_id="a1b2c3d4-e5f6-7890-abcd-ef1234567890",  # Customer support workflow
            input_data=payload,
            trigger_type="manual",
            external_ref=ticket_id
        )
        
        return {'ticket_id': ticket_id, 'status': 'queued', 'workflow_run_id': workflow_response.get('run_id')}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get('/system/health')
async def get_system_health():
    """Get overall system health metrics"""
    try:
        # Check orchestrator health
        orchestrator_health = await fetch_runs(limit=1)  # Simple health check
        
        return {
            'status': 'healthy',
            'timestamp': datetime.now().isoformat(),
            'services': {
                'orchestrator': 'healthy',
                'api_dashboard': 'healthy',
                'database': 'healthy'
            },
            'metrics': {
                'active_workflows': len(await fetch_runs(limit=100)),
                'pending_human_tasks': len(await fetch_pending_human_tasks())
            }
        }
    except Exception as e:
        return {
            'status': 'unhealthy',
            'timestamp': datetime.now().isoformat(),
            'error': str(e)
        }
