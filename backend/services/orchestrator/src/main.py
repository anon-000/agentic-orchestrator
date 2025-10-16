# FILE: services/orchestrator/src/main.py
import asyncio
import uuid
from typing import Optional
from fastapi import Body, FastAPI, HTTPException
from src.config import settings
from src.event_bus.consumer import consumer
from src.event_bus.producer import producer
from src.state.db import init_db
from src.utils.logger import logger
from src.core.enhanced_orchestrator import executor
from src.core.observability import observability_manager
from src.core.hitl_manager import hitl_manager

app = FastAPI(title="Agentic Orchestrator", version="2.0.0")

# Track background tasks
consumer_task = None


@app.on_event('startup')
async def startup():
    global consumer_task
    logger.info('Starting enhanced orchestrator service...')
    # ensure DB tables exist for quick dev path
    await init_db()
    # start kafka producer
    await producer.start()
    # run consumer in background with enhanced orchestrator
    consumer_task = asyncio.create_task(consumer.start(executor.process_event))


@app.on_event('shutdown')
async def shutdown():
    global consumer_task
    logger.info('Shutting down...')
    
    # Stop consumer gracefully
    if consumer_task:
        await consumer.stop()
        consumer_task.cancel()
        try:
            await consumer_task
        except asyncio.CancelledError:
            pass
    
    # Stop producer
    await producer.stop()


@app.get('/health')
async def health():
    return {'status': 'ok', 'version': '2.0.0', 'features': ['dag', 'agentic', 'hybrid']}


# Removed workflow creation endpoint - this should be handled by api-dashboard


@app.post('/runs')
async def start_run(payload: dict = Body(...)):
    """Start a workflow run"""
    wf_id = payload.get('workflow_id')
    if not wf_id:
        raise HTTPException(status_code=400, detail='workflow_id required')
    
    event = {
        'type': 'workflow.triggered',
        'payload': {
            'workflow_id': wf_id,
            'input': payload.get('input', {}),
            'trigger_type': payload.get('trigger_type', 'manual'),
            'external_ref': payload.get('external_ref')
        }
    }
    
    # Use enhanced orchestrator
    await executor.process_event(event)
    return {'status': 'triggered', 'workflow_id': wf_id}


# Removed business-specific endpoints - these should be handled by api-dashboard


# Removed workflow status endpoint - this should be handled by api-dashboard


# Removed workflow management endpoints - these should be handled by api-dashboard
    
# Removed observability and human task endpoints - these should be handled by api-dashboard
