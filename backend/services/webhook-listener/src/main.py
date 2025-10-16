#!/usr/bin/env python3
import asyncio
import json
import logging
import os
import uuid
from datetime import datetime
from typing import Any, Dict, Optional
from fastapi import FastAPI, Request, HTTPException, Depends, Header
from fastapi.responses import JSONResponse
from aiokafka import AIOKafkaProducer
from aiokafka.errors import KafkaConnectionError
from dotenv import load_dotenv
import sys

# Simple webhook event creation without shared dependency
def create_webhook_event(workflow_id: str, payload: dict) -> dict:
    return {
        "type": "webhook.received",
        "workflow_id": workflow_id,
        "payload": payload,
        "timestamp": datetime.utcnow().isoformat()
    }

# Kafka topics
class KafkaTopics:
    WEBHOOK_RECEIVED = "webhook.received"

load_dotenv()

KAFKA = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "kafka:9092")
RETRY_DELAY = int(os.getenv("KAFKA_RETRY_DELAY_SECONDS", "5"))

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("webhook_listener")

app = FastAPI(title="Webhook Listener", version="1.0.0")

class WebhookListener:
    """Webhook listener service that exposes HTTP endpoints for workflow triggers"""
    
    def __init__(self):
        self.producer = None
        self.webhook_endpoints = {}  # Cache for webhook endpoints
        
    async def start(self):
        """Start the webhook listener"""
        self.producer = await self._start_producer()
        await self._load_webhook_endpoints()
        logger.info("Webhook Listener started")
    
    async def stop(self):
        """Stop the webhook listener"""
        if self.producer:
            await self.producer.stop()
    
    async def _start_producer(self) -> AIOKafkaProducer:
        """Start Kafka producer"""
        producer = AIOKafkaProducer(bootstrap_servers=KAFKA)
        while True:
            try:
                await producer.start()
                logger.info("Webhook Listener producer connected to %s", KAFKA)
                return producer
            except KafkaConnectionError as exc:
                logger.warning("Kafka not ready (%s); retrying in %s seconds", exc, RETRY_DELAY)
                await asyncio.sleep(RETRY_DELAY)
    
    async def _load_webhook_endpoints(self):
        """Load webhook endpoints from database (simplified for now)"""
        # In a real implementation, this would query the database
        # For now, we'll use a simple in-memory cache
        pass
    
    async def register_webhook_endpoint(self, endpoint_path: str, workflow_id: str, 
                                      method: str = "POST", auth_config: Dict = None):
        """Register a new webhook endpoint"""
        self.webhook_endpoints[endpoint_path] = {
            "workflow_id": workflow_id,
            "method": method,
            "auth_config": auth_config or {}
        }
        logger.info("Registered webhook endpoint: %s -> workflow %s", endpoint_path, workflow_id)
    
    async def trigger_workflow(self, endpoint_path: str, request_data: Dict[str, Any]) -> str:
        """Trigger workflow via webhook"""
        if endpoint_path not in self.webhook_endpoints:
            raise HTTPException(status_code=404, detail="Webhook endpoint not found")
        
        webhook_config = self.webhook_endpoints[endpoint_path]
        workflow_id = webhook_config["workflow_id"]
        
        # Create webhook event
        webhook_event = create_webhook_event(
            workflow_id=workflow_id,
            payload={
                "body": request_data.get("body", {}),
                "workflow_id": workflow_id,
                "trigger_type": "webhook",
                "external_ref": f"webhook-{uuid.uuid4()}",
                "endpoint_path": endpoint_path,
                "method": webhook_config["method"],
                "headers": request_data.get("headers", {}),
                "query_params": request_data.get("query_params", {})
            }
        )
        
        # Emit webhook received event
        await self.producer.send_and_wait(
            KafkaTopics.WEBHOOK_RECEIVED,
            json.dumps(webhook_event).encode(),
            key=workflow_id.encode(),
        )
        
        logger.info("Webhook triggered workflow %s via endpoint %s", workflow_id, endpoint_path)
        return workflow_id

# Global webhook listener instance
webhook_listener = WebhookListener()

@app.on_event("startup")
async def startup():
    await webhook_listener.start()

@app.on_event("shutdown")
async def shutdown():
    await webhook_listener.stop()

@app.get("/health")
async def health():
    return {"status": "ok", "service": "webhook-listener"}

@app.post("/webhook/{endpoint_path:path}")
async def webhook_endpoint(
    endpoint_path: str,
    request: Request,
    content_type: str = Header(None, alias="content-type")
):
    """Generic webhook endpoint handler"""
    try:
        # Extract request data
        body = await request.body()
        headers = dict(request.headers)
        query_params = dict(request.query_params)
        
        # Try to parse JSON body
        try:
            if body:
                body_data = json.loads(body.decode())
            else:
                body_data = {}
        except:
            body_data = {"raw_body": body.decode() if body else ""}
        
        request_data = {
            "body": body_data,
            "headers": headers,
            "query_params": query_params,
            "method": request.method,
            "url": str(request.url)
        }
        
        # Trigger workflow
        workflow_id = await webhook_listener.trigger_workflow(endpoint_path, request_data)
        
        return JSONResponse(
            status_code=200,
            content={
                "status": "accepted",
                "workflow_id": workflow_id,
                "message": "Webhook received and workflow triggered"
            }
        )
        
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Error processing webhook request")
        raise HTTPException(status_code=500, detail=str(exc))

@app.get("/webhook/{endpoint_path:path}")
async def webhook_get_endpoint(
    endpoint_path: str,
    request: Request
):
    """Handle GET requests to webhook endpoints"""
    return await webhook_endpoint(endpoint_path, request)

@app.put("/webhook/{endpoint_path:path}")
async def webhook_put_endpoint(
    endpoint_path: str,
    request: Request
):
    """Handle PUT requests to webhook endpoints"""
    return await webhook_endpoint(endpoint_path, request)

@app.delete("/webhook/{endpoint_path:path}")
async def webhook_delete_endpoint(
    endpoint_path: str,
    request: Request
):
    """Handle DELETE requests to webhook endpoints"""
    return await webhook_endpoint(endpoint_path, request)

@app.post("/admin/webhooks/register")
async def register_webhook(
    endpoint_path: str,
    workflow_id: str,
    method: str = "POST",
    auth_config: Dict[str, Any] = None
):
    """Register a new webhook endpoint (admin endpoint)"""
    try:
        await webhook_listener.register_webhook_endpoint(
            endpoint_path, workflow_id, method, auth_config
        )
        return {"status": "registered", "endpoint_path": endpoint_path, "workflow_id": workflow_id}
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))

@app.get("/admin/webhooks")
async def list_webhooks():
    """List all registered webhook endpoints"""
    return {"webhooks": webhook_listener.webhook_endpoints}

@app.delete("/admin/webhooks/{endpoint_path:path}")
async def unregister_webhook(endpoint_path: str):
    """Unregister a webhook endpoint"""
    if endpoint_path in webhook_listener.webhook_endpoints:
        del webhook_listener.webhook_endpoints[endpoint_path]
        return {"status": "unregistered", "endpoint_path": endpoint_path}
    else:
        raise HTTPException(status_code=404, detail="Webhook endpoint not found")

# Example webhook endpoints for testing
@app.on_event("startup")
async def register_example_endpoints():
    """Register some example webhook endpoints"""
    await webhook_listener.register_webhook_endpoint(
        "github", "example-workflow-id", "POST"
    )
    await webhook_listener.register_webhook_endpoint(
        "stripe", "payment-workflow-id", "POST"
    )
    await webhook_listener.register_webhook_endpoint(
        "slack", "notification-workflow-id", "POST"
    )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
