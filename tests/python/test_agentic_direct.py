#!/usr/bin/env python3
"""
Direct test of agentic-worker without going through the full workflow
"""
import asyncio
import json
import uuid
from datetime import datetime
from aiokafka import AIOKafkaProducer
import os

KAFKA_BOOTSTRAP_SERVERS = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")

async def test_agentic_worker():
    """Test agentic worker directly"""
    producer = AIOKafkaProducer(bootstrap_servers=KAFKA_BOOTSTRAP_SERVERS)
    await producer.start()
    
    try:
        # Create test data
        test_ticket = {
            "ticket_id": "DIRECT-TEST-001",
            "customer_email": "test@example.com",
            "ticket_content": "Hi, I need help with my billing. I was charged twice this month and I don't understand why. Can you please help me resolve this?",
            "priority": "medium"
        }
        
        # Create agentic task event
        agentic_task = {
            "type": "agentic.task.requested",
            "runId": str(uuid.uuid4()),
            "nodeId": "a1b2c3d4-e5f6-7890-abcd-ef1234567892",  # AI Ticket Classifier node
            "nodeRunId": str(uuid.uuid4()),
            "workflowId": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
            "payload": {
                "input_data": test_ticket,
                "node_config": {
                    "model": "qwen2:7b",
                    "max_tokens": 1000,
                    "temperature": 0.3,
                    "instructions": "Analyze the support ticket content and determine: 1) Urgency level (low/medium/high/critical), 2) Category (technical/billing/general), 3) Suggested routing (auto-resolve/escalate-to-human/assign-to-specialist), 4) Confidence in classification. Consider customer sentiment, technical complexity, and business impact."
                },
                "current_state": {},
                "conversation_history": [],
                "previous_decisions": [],
                "timeout_seconds": 300,
                "retry_config": {}
            }
        }
        
        print("🚀 Testing Agentic Worker Directly")
        print("=" * 50)
        print(f"📧 Test Ticket: {test_ticket['ticket_id']}")
        print(f"   Customer: {test_ticket['customer_email']}")
        print(f"   Priority: {test_ticket['priority']}")
        print(f"   Content: {test_ticket['ticket_content']}")
        print()
        
        # Send to agentic worker
        await producer.send_and_wait(
            "agentic.task.requested",
            json.dumps(agentic_task).encode(),
            key=agentic_task["runId"].encode()
        )
        
        print("✅ Task sent to agentic-worker!")
        print()
        print("🔍 Monitor the agentic worker logs:")
        print("   docker logs agentic-worker --tail 20")
        print()
        print("📊 Expected behavior:")
        print("   - Agentic worker should process the ticket")
        print("   - LLM should analyze the content")
        print("   - Should return structured decision with:")
        print("     - Urgency: medium/high (billing issue)")
        print("     - Category: billing")
        print("     - Routing: escalate-to-human or assign-to-specialist")
        print("     - Confidence: > 0.7")
        
    finally:
        await producer.stop()

if __name__ == "__main__":
    asyncio.run(test_agentic_worker())
