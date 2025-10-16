#!/usr/bin/env python3
"""
Agentic Worker Service

A generic agentic worker that uses LLMs to make dynamic decisions in workflows.
Supports:
- Dynamic branching based on LLM reasoning
- Looping and retry logic
- Context memory and conversation history
- Structured output for workflow orchestration
"""

import asyncio
import json
import logging
import os
import uuid
from typing import Any, Dict, Optional, List
from datetime import datetime, timezone

import httpx
from aiokafka import AIOKafkaConsumer, AIOKafkaProducer
from aiokafka.errors import KafkaConnectionError
from dotenv import load_dotenv
from pydantic import BaseModel, Field

load_dotenv()

# Configuration
KAFKA = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "kafka:9092")
CONSUME_TOPIC = os.getenv("CONSUME_TOPIC", "agentic.task.requested")
PRODUCE_TOPIC = os.getenv("PRODUCE_TOPIC", "agentic.task.completed")
CONSUMER_GROUP = os.getenv("CONSUMER_GROUP", "agentic-worker-group")
OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://host.docker.internal:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2:7b")
RETRY_DELAY = int(os.getenv("KAFKA_RETRY_DELAY_SECONDS", "5"))

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("agentic_worker")

# Pydantic models for structured output
class AgentDecision(BaseModel):
    """Structured output from agent reasoning"""
    action: str = Field(..., description="Next action to take")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Confidence in decision (0-1)")
    reasoning: str = Field(..., description="Natural language explanation of decision")
    data: Dict[str, Any] = Field(default_factory=dict, description="Additional data to pass forward")
    next_nodes: Optional[List[str]] = Field(None, description="Specific next nodes to execute (for branching)")
    should_loop: bool = Field(default=False, description="Whether to loop back to current node")
    loop_condition: Optional[str] = Field(None, description="Condition for looping")
    human_review_required: bool = Field(default=False, description="Whether human review is needed")

class AgentContext(BaseModel):
    """Context memory for agent reasoning"""
    workflow_id: str
    run_id: str
    node_id: str
    conversation_history: List[Dict[str, Any]] = Field(default_factory=list)
    previous_decisions: List[AgentDecision] = Field(default_factory=list)
    current_state: Dict[str, Any] = Field(default_factory=dict)

# Generic prompt template for agentic workflows
AGENTIC_PROMPT_TEMPLATE = """
You are an intelligent workflow agent. You will receive context about a workflow execution and need to make a decision about what to do next.

## Context:
- Workflow ID: {workflow_id}
- Run ID: {run_id}
- Node ID: {node_id}
- Node Name: {node_name}
- Node Instructions: {instructions}

## Current State:
{current_state}

## Input Data:
{input_data}

## Conversation History:
{conversation_history}

## Previous Decisions:
{previous_decisions}

## Available Actions:
- continue: Continue to next node(s) in workflow
- branch: Branch to specific nodes based on conditions
- loop: Loop back to current node with conditions
- pause: Pause workflow for human review
- complete: Mark workflow as complete
- fail: Mark workflow as failed

## Required Output Format:
Return a JSON object with these exact fields:
{{
    "action": "continue|branch|loop|pause|complete|fail",
    "confidence": 0.0-1.0,
    "reasoning": "Your reasoning for this decision",
    "data": {{"key": "value"}},
    "next_nodes": ["node_id1", "node_id2"] (only if action is "branch"),
    "should_loop": true/false (only if action is "loop"),
    "loop_condition": "condition description" (only if action is "loop"),
    "human_review_required": true/false
}}

## Instructions:
{instructions}

Make your decision based on the context and instructions provided.
"""

async def call_llm(prompt: str, model: str = OLLAMA_MODEL) -> Optional[str]:
    """Call LLM (Ollama) with the given prompt"""
    url = f"{OLLAMA_HOST.rstrip('/')}/api/generate"
    payload = {
        "model": model,
        "prompt": prompt,
        "stream": False,
        "options": {
            "temperature": 0.7,
            "top_p": 0.9,
            "max_tokens": 2000
        }
    }
    
    try:
        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(url, json=payload)
            response.raise_for_status()
            data = response.json()
            return data.get("response")
    except Exception as exc:
        logger.error("LLM request failed: %s", exc)
        return None

def parse_agent_output(text: Optional[str], context: AgentContext) -> AgentDecision:
    """Parse LLM output into structured AgentDecision"""
    if not text:
        return create_fallback_decision(context)
    
    # Clean the response
    cleaned = text.strip()
    if cleaned.startswith("```json"):
        cleaned = cleaned[7:]
    if cleaned.startswith("```"):
        cleaned = cleaned[3:]
    if cleaned.endswith("```"):
        cleaned = cleaned[:-3]
    
    try:
        data = json.loads(cleaned)
        
        # Validate and create AgentDecision
        decision = AgentDecision(
            action=data.get("action", "continue"),
            confidence=min(max(float(data.get("confidence", 0.5)), 0.0), 1.0),
            reasoning=data.get("reasoning", "LLM generated decision"),
            data=data.get("data", {}),
            next_nodes=data.get("next_nodes"),
            should_loop=data.get("should_loop", False),
            loop_condition=data.get("loop_condition"),
            human_review_required=data.get("human_review_required", False)
        )
        
        return decision
        
    except Exception as exc:
        logger.warning("Failed to parse LLM output (%s), using fallback", exc)
        return create_fallback_decision(context)

def create_fallback_decision(context: AgentContext) -> AgentDecision:
    """Create a fallback decision when LLM fails"""
    return AgentDecision(
        action="continue",
        confidence=0.3,
        reasoning="Fallback decision due to LLM parsing failure",
        data={"fallback": True},
        human_review_required=True
    )

def build_conversation_history(history: List[Dict[str, Any]]) -> str:
    """Build conversation history string for prompt"""
    if not history:
        return "No previous conversation history."
    
    formatted_history = []
    for entry in history:
        timestamp = entry.get("timestamp", "unknown")
        event = entry.get("event", "unknown")
        payload = entry.get("payload", {})
        formatted_history.append(f"[{timestamp}] {event}: {json.dumps(payload, indent=2)}")
    
    return "\n".join(formatted_history)

def build_previous_decisions(decisions: List[AgentDecision]) -> str:
    """Build previous decisions string for prompt"""
    if not decisions:
        return "No previous decisions."
    
    formatted_decisions = []
    for i, decision in enumerate(decisions):
        formatted_decisions.append(
            f"Decision {i+1}: {decision.action} (confidence: {decision.confidence}) - {decision.reasoning}"
        )
    
    return "\n".join(formatted_decisions)

async def handle_agentic_task(msg_value: bytes, producer: AIOKafkaProducer) -> None:
    """Handle agentic task request"""
    try:
        data = json.loads(msg_value.decode())
    except Exception:
        logger.exception("Invalid agentic task payload")
        return
    
    # Extract task information
    run_id = data.get("runId")
    node_id = data.get("nodeId")
    node_run_id = data.get("nodeRunId")
    workflow_id = data.get("workflowId")
    
    payload = data.get("payload", {})
    node_config = payload.get("node_config", {})
    input_data = payload.get("input_data", {})
    current_state = payload.get("current_state", {})
    conversation_history = payload.get("conversation_history", [])
    previous_decisions = payload.get("previous_decisions", [])
    
    logger.info("Processing agentic task for workflow %s, node %s", workflow_id, node_id)
    
    # Build context
    context = AgentContext(
        workflow_id=workflow_id or "unknown",
        run_id=run_id or "unknown",
        node_id=node_id or "unknown",
        conversation_history=conversation_history,
        previous_decisions=[AgentDecision(**d) if isinstance(d, dict) else d for d in previous_decisions],
        current_state=current_state
    )
    
    # Build prompt
    prompt = AGENTIC_PROMPT_TEMPLATE.format(
        workflow_id=context.workflow_id,
        run_id=context.run_id,
        node_id=context.node_id,
        node_name=node_config.get("name", "Unknown Node"),
        instructions=node_config.get("instructions", "Process the input and decide next steps"),
        current_state=json.dumps(current_state, indent=2),
        input_data=json.dumps(input_data, indent=2),
        conversation_history=build_conversation_history(conversation_history),
        previous_decisions=build_previous_decisions(context.previous_decisions)
    )
    
    # Get LLM decision
    llm_output = await call_llm(prompt)
    decision = parse_agent_output(llm_output, context)
    
    # Log the decision
    logger.info(
        "Agent decision: %s (confidence: %.2f) - %s",
        decision.action,
        decision.confidence,
        decision.reasoning
    )
    
    # Create completion event
    completed_event = {
        "type": PRODUCE_TOPIC,
        "runId": run_id,
        "nodeId": node_id,
        "nodeRunId": node_run_id,
        "workflowId": workflow_id,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "payload": {
            "decision": decision.dict(),
            "llm_output": llm_output,
            "context": context.dict(),
            "processing_time_ms": 0  # Could add timing if needed
        }
    }
    
    # Send completion event
    await producer.send_and_wait(
        PRODUCE_TOPIC,
        json.dumps(completed_event).encode(),
        key=(run_id or "").encode(),
    )
    
    logger.info(
        "Agentic task completed for workflow %s, node %s with action: %s",
        workflow_id, node_id, decision.action
    )

async def _start_producer() -> AIOKafkaProducer:
    """Start Kafka producer"""
    producer = AIOKafkaProducer(bootstrap_servers=KAFKA)
    while True:
        try:
            await producer.start()
            logger.info("Agentic worker producer connected to %s", KAFKA)
            return producer
        except KafkaConnectionError as exc:
            logger.warning("Kafka not ready (%s); retrying in %s seconds", exc, RETRY_DELAY)
            await asyncio.sleep(RETRY_DELAY)

async def _start_consumer() -> AIOKafkaConsumer:
    """Start Kafka consumer"""
    consumer = AIOKafkaConsumer(
        CONSUME_TOPIC,
        bootstrap_servers=KAFKA,
        group_id=CONSUMER_GROUP,
        auto_offset_reset="earliest",
    )
    while True:
        try:
            await consumer.start()
            logger.info("Agentic worker consumer subscribed to %s", CONSUME_TOPIC)
            return consumer
        except KafkaConnectionError as exc:
            logger.warning("Kafka not ready (%s); retrying in %s seconds", exc, RETRY_DELAY)
            await asyncio.sleep(RETRY_DELAY)

async def consumer_loop() -> None:
    """Main consumer loop"""
    producer: AIOKafkaConsumer | None = None
    consumer: AIOKafkaConsumer | None = None

    try:
        producer = await _start_producer()
        consumer = await _start_consumer()
        logger.info("Agentic worker listening on %s", CONSUME_TOPIC)

        async for msg in consumer:
            await handle_agentic_task(msg.value, producer)
    finally:
        if consumer is not None:
            await consumer.stop()
        if producer is not None:
            await producer.stop()

def main() -> None:
    """Main entry point"""
    try:
        asyncio.run(consumer_loop())
    except KeyboardInterrupt:
        logger.info("Agentic worker interrupted, shutting down")

if __name__ == "__main__":
    main()
