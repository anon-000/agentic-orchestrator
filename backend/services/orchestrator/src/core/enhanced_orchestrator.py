# FILE: services/orchestrator/src/core/enhanced_orchestrator.py
from __future__ import annotations

import uuid
import json
import time
import re
from typing import Any, Dict, List, Optional, Tuple, Set
from datetime import datetime, timezone
from enum import Enum

from sqlalchemy import select, and_, or_
from sqlalchemy.sql import func
from src.utils.logger import logger

from src.config import settings
from src.event_bus.producer import producer
from src.state.db import AsyncSessionLocal
from src.state.models import (
    HumanTask, Node, NodeConnection, NodeRun, Workflow, WorkflowRun, 
    EventLog, Snapshot
)
from src.core.error_handler import error_handler, recovery_manager
from src.core.hitl_manager import hitl_manager, HITLTrigger

# Import shared events
from shared.events import (
    EventType, NodeType, RunStatus, NodeRunStatus, HumanTaskStatus,
    create_workflow_event, create_node_event, create_task_event,
    create_human_task_event, create_error_event, KafkaTopics, event_to_dict
)

KafkaMessage = Tuple[str, Optional[str], Dict[str, Any]]


class ExecutionMode(Enum):
    DAG = "dag"
    AGENTIC = "agentic"
    HYBRID = "hybrid"


class WorkflowExecutor:
    """Enhanced workflow executor supporting DAG and non-DAG execution"""
    
    def __init__(self):
        self.execution_graphs = {}  # Cache for workflow execution graphs
        
    async def process_event(self, event: Dict[str, Any]) -> None:
        """Main event processing entry point"""
        event_type = event.get("type")
        logger.info("Processing event type=%s", event_type)
        
        try:
            # Log event for audit trail
            await self._log_event(event)
            
            # Route to appropriate handler
            if event_type == KafkaTopics.WORKFLOW_TRIGGERED:
                await self._handle_workflow_triggered(event)
            elif event_type == EventType.NODE_COMPLETED.value:
                await self._handle_node_completed(event)
            elif event_type == KafkaTopics.TASK_COMPLETED:
                await self._handle_task_completed(event)
            elif event_type == KafkaTopics.AGENT_COMPLETED:
                await self._handle_agent_completed(event)
            elif event_type == "agentic.task.completed":
                await self._handle_agentic_task_completed(event)
            elif event_type == KafkaTopics.HUMAN_TASK_COMPLETED:
                await self._handle_human_task_completed(event)
            elif event_type == KafkaTopics.WEBHOOK_RECEIVED:
                await self._handle_webhook_received(event)
            elif event_type == KafkaTopics.SCHEDULED_TASK_TRIGGERED:
                await self._handle_scheduled_task_triggered(event)
            elif event_type == EventType.ERROR_OCCURRED.value:
                await self._handle_error_occurred(event)
            elif event_type == "workflow.replay":
                await self._handle_workflow_replay(event)
            elif event_type == "workflow.resumed":
                await self._handle_workflow_resumed(event)
            else:
                logger.warning("Unhandled event type: %s", event_type)
                
        except Exception as exc:
            logger.exception("Error processing event %s", event_type)
            await self._handle_processing_error(event, exc)
    
    async def _log_event(self, event: Dict[str, Any]) -> None:
        """Log event to database for audit trail"""
        async with AsyncSessionLocal() as session:
            event_log = EventLog(
                id=uuid.uuid4(),
                topic=event.get("topic", "unknown"),
                key=event.get("key"),
                event_type=event.get("type"),
                workflow_id=event.get("workflow_id"),
                run_id=event.get("runId") or event.get("run_id"),
                node_id=event.get("nodeId") or event.get("node_id"),
                payload=event.get("payload"),
                meta={
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "source": "orchestrator"
                }
            )
            session.add(event_log)
            await session.commit()
    
    async def _handle_workflow_triggered(self, event: Dict[str, Any]) -> None:
        """Handle workflow trigger events"""
        payload = event.get("payload") or {}
        workflow_id = payload.get("workflow_id")
        
        if not workflow_id:
            logger.warning("workflow.triggered missing workflow_id")
            return
        
        async with AsyncSessionLocal() as session:
            async with session.begin():
                # Get workflow and validate
                workflow = await session.get(Workflow, uuid.UUID(workflow_id))
                if not workflow:
                    logger.error("Workflow %s not found", workflow_id)
                    return
                
                if workflow.status != "published":
                    logger.warning("Workflow %s is not published, status: %s", workflow_id, workflow.status)
                    return
                
                # Create workflow run
                run_id = str(uuid.uuid4())
                run = WorkflowRun(
                    id=run_id,
                    workflow_id=uuid.UUID(workflow_id),
                    status=RunStatus.RUNNING.value,
                    external_ref=payload.get("external_ref", f"run-{run_id}"),
                    trigger_type=payload.get("trigger_type", "manual"),
                    trigger_data=payload,
                    input_data=payload.get("input", {}),
                    current_state={
                        "status": RunStatus.RUNNING.value,
                        "input": payload.get("input", {}),
                        "execution_mode": self._determine_execution_mode(workflow),
                        "history": [
                            {
                                "event": KafkaTopics.WORKFLOW_TRIGGERED,
                                "timestamp": datetime.now(timezone.utc).isoformat(),
                                "payload": payload
                            }
                        ]
                    }
                )
                session.add(run)
                await session.flush()
                
                # Create initial snapshot
                await self._create_snapshot(session, run_id, "workflow_started")
                
                # Start workflow execution
                await self._start_workflow_execution(session, run, workflow)
    
    async def _start_workflow_execution(self, session, run: WorkflowRun, workflow: Workflow) -> None:
        """Start workflow execution based on mode"""
        execution_mode = run.current_state.get("execution_mode", ExecutionMode.DAG.value)
        
        if execution_mode == ExecutionMode.DAG.value:
            await self._execute_dag_workflow(session, run, workflow)
        elif execution_mode == ExecutionMode.AGENTIC.value:
            await self._execute_agentic_workflow(session, run, workflow)
        else:  # HYBRID
            await self._execute_hybrid_workflow(session, run, workflow)
    
    async def _execute_dag_workflow(self, session, run: WorkflowRun, workflow: Workflow) -> None:
        """Execute DAG-based workflow"""
        # Get start nodes
        start_nodes_stmt = (
            select(Node)
            .where(Node.workflow_id == workflow.id)
            .where(Node.is_start_node == True)
        )
        result = await session.execute(start_nodes_stmt)
        start_nodes = result.scalars().all()
        
        if not start_nodes:
            # If no start nodes defined, find nodes with no incoming connections
            all_nodes_stmt = select(Node).where(Node.workflow_id == workflow.id)
            all_nodes_result = await session.execute(all_nodes_stmt)
            all_nodes = all_nodes_result.scalars().all()
            
            # Find nodes with no incoming connections
            start_nodes = []
            for node in all_nodes:
                incoming_stmt = (
                    select(NodeConnection)
                    .where(NodeConnection.to_node == node.id)
                )
                incoming_result = await session.execute(incoming_stmt)
                if not incoming_result.scalars().first():
                    start_nodes.append(node)
        
        if not start_nodes:
            logger.error("No start nodes found for workflow %s", workflow.id)
            await self._fail_workflow(session, run, "No start nodes found")
            return
        
        # Execute start nodes in parallel
        events_to_emit = []
        for start_node in start_nodes:
            events_to_emit.extend(
                await self._enqueue_node_execution(session, run, start_node, run.input_data)
            )
        
        await self._emit_events(events_to_emit)
    
    async def _execute_agentic_workflow(self, session, run: WorkflowRun, workflow: Workflow) -> None:
        """Execute agentic workflow with dynamic decision making"""
        # Find agentic nodes
        agentic_nodes_stmt = (
            select(Node)
            .where(Node.workflow_id == workflow.id)
            .where(Node.type == NodeType.AGENTIC_WORKER.value)
        )
        result = await session.execute(agentic_nodes_stmt)
        agentic_nodes = result.scalars().all()
        
        if not agentic_nodes:
            logger.error("No agentic nodes found for agentic workflow %s", workflow.id)
            await self._fail_workflow(session, run, "No agentic nodes found")
            return
        
        # Initialize agentic context in workflow state
        current_state = run.current_state or {}
        current_state["agentic_context"] = {
            "conversation_history": [],
            "previous_decisions": [],
            "current_node": str(agentic_nodes[0].id),
            "execution_path": [],
            "loop_count": 0,
            "max_loops": 10  # Prevent infinite loops
        }
        run.current_state = current_state
        
        # Start with the first agentic node
        primary_agent = agentic_nodes[0]
        events_to_emit = await self._enqueue_agentic_node_execution(
            session, run, primary_agent, run.input_data
        )
        
        await self._emit_events(events_to_emit)
    
    async def _execute_hybrid_workflow(self, session, run: WorkflowRun, workflow: Workflow) -> None:
        """Execute hybrid workflow combining DAG and agentic elements"""
        # Start with DAG execution, but allow agentic nodes to influence flow
        await self._execute_dag_workflow(session, run, workflow)
    
    async def _handle_node_completed(self, event: Dict[str, Any]) -> None:
        """Handle node completion events"""
        node_run_id = event.get("nodeRunId") or event.get("node_run_id")
        run_id = event.get("runId") or event.get("run_id")
        
        if not node_run_id or not run_id:
            logger.warning("node.completed missing identifiers")
            return
        
        async with AsyncSessionLocal() as session:
            async with session.begin():
                # Get node run and workflow run
                node_run = await session.get(NodeRun, uuid.UUID(node_run_id))
                workflow_run = await session.get(WorkflowRun, uuid.UUID(run_id))
                
                if not node_run or not workflow_run:
                    logger.warning("NodeRun %s or WorkflowRun %s not found", node_run_id, run_id)
                    return
                
                node_stmt = select(Node).where(Node.id == node_run.node_id)
                node_result = await session.execute(node_stmt)
                node = node_result.scalar_one_or_none()

                await self._finalize_node_completion(
                    session,
                    workflow_run,
                    node_run,
                    event.get("payload", {}),
                    node=node
                )
    
    async def _continue_dag_execution(self, session, workflow_run: WorkflowRun, completed_node_run: NodeRun) -> None:
        """Continue DAG execution after node completion"""
        # Get outgoing connections
        connections_stmt = (
            select(NodeConnection)
            .where(NodeConnection.from_node == completed_node_run.node_id)
        )
        result = await session.execute(connections_stmt)
        connections = result.scalars().all()
        
        if not connections:
            # No outgoing connections - check if this is an end node
            node_stmt = select(Node).where(Node.id == completed_node_run.node_id)
            node_result = await session.execute(node_stmt)
            node = node_result.scalar_one_or_none()
            
            if node and node.is_end_node:
                await self._complete_workflow(session, workflow_run)
            else:
                logger.warning("No outgoing connections from node %s", completed_node_run.node_id)
        else:
            # Evaluate connections and execute next nodes
            events_to_emit = []
            for connection in connections:
                if await self._evaluate_connection_condition(connection, completed_node_run.output_data):
                    # Get target node
                    target_node_stmt = select(Node).where(Node.id == connection.to_node)
                    target_result = await session.execute(target_node_stmt)
                    target_node = target_result.scalar_one_or_none()
                    
                    if target_node:
                        events_to_emit.extend(
                            await self._enqueue_node_execution(
                                session, workflow_run, target_node, completed_node_run.output_data
                            )
                        )
            
            await self._emit_events(events_to_emit)
    
    async def _continue_agentic_execution(self, session, workflow_run: WorkflowRun, completed_node_run: NodeRun) -> None:
        """Continue agentic execution after node completion"""
        output = completed_node_run.output_data or {}
        decision = output.get("decision", {})
        
        # Extract decision details
        action = decision.get("action", "continue")
        confidence = decision.get("confidence", 0)
        reasoning = decision.get("reasoning", "")
        next_nodes = decision.get("next_nodes", [])
        should_loop = decision.get("should_loop", False)
        human_review_required = decision.get("human_review_required", False)
        
        # Update agentic context
        current_state = workflow_run.current_state or {}
        agentic_context = current_state.get("agentic_context", {})
        
        # Initialize agentic context if not present
        if "conversation_history" not in agentic_context:
            agentic_context["conversation_history"] = []
        if "previous_decisions" not in agentic_context:
            agentic_context["previous_decisions"] = []
        if "execution_path" not in agentic_context:
            agentic_context["execution_path"] = []
        if "loop_count" not in agentic_context:
            agentic_context["loop_count"] = 0
        
        # Add to conversation history
        agentic_context["conversation_history"].append({
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "event": "agent.decision",
            "node_id": str(completed_node_run.node_id),
            "payload": {
                "action": action,
                "confidence": confidence,
                "reasoning": reasoning
            }
        })
        
        # Add to previous decisions
        agentic_context["previous_decisions"].append(decision)
        
        # Handle different actions
        if human_review_required or action == "pause":
            # Create human task for review
            await self._create_human_task(session, workflow_run, completed_node_run, output)
        elif action == "complete":
            await self._complete_workflow(session, workflow_run)
        elif action == "fail":
            await self._fail_workflow(session, workflow_run, f"Agent decided to fail: {reasoning}")
        elif action == "loop" and should_loop:
            # Check loop limits
            agentic_context["loop_count"] = agentic_context.get("loop_count", 0) + 1
            if agentic_context["loop_count"] > agentic_context.get("max_loops", 10):
                await self._fail_workflow(session, workflow_run, "Maximum loop count exceeded")
                return
            
            # Loop back to current node
            node_stmt = select(Node).where(Node.id == completed_node_run.node_id)
            node_result = await session.execute(node_stmt)
            node = node_result.scalar_one_or_none()
            
            if node:
                events_to_emit = await self._enqueue_agentic_node_execution(
                    session, workflow_run, node, output.get("data", {})
                )
                await self._emit_events(events_to_emit)
        elif action == "branch" and next_nodes:
            # Branch to specific nodes
            events_to_emit = []
            for node_id in next_nodes:
                target_node_stmt = select(Node).where(Node.id == uuid.UUID(node_id))
                target_result = await session.execute(target_node_stmt)
                target_node = target_result.scalar_one_or_none()
                
                if target_node:
                    if target_node.type == NodeType.AGENTIC_WORKER.value:
                        events_to_emit.extend(
                            await self._enqueue_agentic_node_execution(
                                session, workflow_run, target_node, output.get("data", {})
                            )
                        )
                    else:
                        events_to_emit.extend(
                            await self._enqueue_node_execution(
                                session, workflow_run, target_node, output.get("data", {})
                            )
                        )
            
            await self._emit_events(events_to_emit)
        else:
            # Default: continue to next nodes in workflow
            await self._continue_dag_execution(session, workflow_run, completed_node_run)
        
        # Update workflow state
        workflow_run.current_state = current_state
    
    async def _continue_hybrid_execution(self, session, workflow_run: WorkflowRun, completed_node_run: NodeRun) -> None:
        """Continue hybrid execution after node completion"""
        output = completed_node_run.output_data or {}
        
        # Check if this was an agentic node
        node_stmt = select(Node).where(Node.id == completed_node_run.node_id)
        node_result = await session.execute(node_stmt)
        node = node_result.scalar_one_or_none()
        
        if node and self._normalize_node_type(node.type) == NodeType.AGENTIC_WORKER.value:
            # Use agentic logic
            await self._continue_agentic_execution(session, workflow_run, completed_node_run)
        else:
            # Use DAG logic
            await self._continue_dag_execution(session, workflow_run, completed_node_run)
    
    async def _evaluate_connection_condition(self, connection: NodeConnection, node_output: Dict[str, Any]) -> bool:
        """Evaluate connection condition to determine if path should be taken"""
        condition = connection.condition or {}
        
        if not condition:
            return True  # No condition means always take this path
        
        condition_type = condition.get("type")
        
        if condition_type == "rule_match":
            rule_id = condition.get("rule_id")
            matched_ids = (node_output or {}).get("matched_rule_ids", [])
            return bool(rule_id) and rule_id in matched_ids
        
        if condition_type == "expression":
            # Simple expression evaluation (in production, use a proper expression evaluator)
            expression = condition.get("expression", "")
            try:
                # This is a simplified evaluator - in production, use a proper library
                if "confidence >" in expression:
                    threshold = float(expression.split(">")[1].strip())
                    confidence = node_output.get("confidence", 0)
                    return confidence > threshold
                elif "status ==" in expression:
                    expected_status = expression.split("==")[1].strip().strip('"')
                    actual_status = node_output.get("status", "")
                    return actual_status == expected_status
            except Exception as exc:
                logger.warning("Error evaluating condition %s: %s", expression, exc)
                return False
        
        elif condition_type == "field_match":
            field = condition.get("field")
            value = condition.get("value")
            return node_output.get(field) == value
        
        return True
    
    async def _enqueue_node_execution(self, session, run: WorkflowRun, node: Node, input_data: Dict[str, Any]) -> List[KafkaMessage]:
        """Enqueue a node for execution"""
        node_run_id = str(uuid.uuid4())
        normalized_type = self._normalize_node_type(node.type)
        
        # Create node run
        node_run = NodeRun(
            id=node_run_id,
            run_id=run.id,
            node_id=node.id,
            status=NodeRunStatus.PENDING.value,
            input_data=input_data,
            started_at=datetime.now(timezone.utc)
        )
        session.add(node_run)
        await session.flush()
        
        # Update node run status
        node_run.status = NodeRunStatus.RUNNING.value
        session.add(node_run)
        
        # Conditional nodes are handled within the orchestrator.
        if normalized_type == NodeType.CONDITIONAL_NODE.value:
            await self._execute_conditional_node(session, run, node, node_run, input_data)
            return []
        
        # Webhook-listener nodes are completed immediately since they're just endpoints
        if normalized_type == NodeType.WEBHOOK_LISTENER.value:
            await self._complete_webhook_listener_node(session, run, node, node_run, input_data)
            return []
        
        # Determine topic based on node type
        topic = self._get_topic_for_node_type(normalized_type)
        
        # Create event payload
        event_payload = {
            "runId": str(run.id),
            "nodeId": str(node.id),
            "nodeRunId": node_run_id,
            "workflowId": str(run.workflow_id),
            "payload": {
                "input_data": input_data,
                "node_config": node.config or {},
                "task_type": normalized_type,
                "timeout_seconds": node.timeout_seconds or 300,
                "retry_config": node.retry_config or {}
            }
        }
        
        return [(topic, str(run.id), event_payload)]
    
    async def _enqueue_agentic_node_execution(self, session, run: WorkflowRun, node: Node, input_data: Dict[str, Any]) -> List[KafkaMessage]:
        """Enqueue an agentic node for execution with context"""
        node_run_id = str(uuid.uuid4())
        
        # Create node run
        node_run = NodeRun(
            id=node_run_id,
            run_id=run.id,
            node_id=node.id,
            status=NodeRunStatus.PENDING.value,
            input_data=input_data,
            started_at=datetime.now(timezone.utc)
        )
        session.add(node_run)
        await session.flush()
        
        # Update node run status
        node_run.status = NodeRunStatus.RUNNING.value
        session.add(node_run)
        
        # Get agentic context
        current_state = run.current_state or {}
        agentic_context = current_state.get("agentic_context", {})
        
        # Create event payload with agentic context
        event_payload = {
            "runId": str(run.id),
            "nodeId": str(node.id),
            "nodeRunId": node_run_id,
            "workflowId": str(run.workflow_id),
            "payload": {
                "input_data": input_data,
                "node_config": node.config or {},
                "current_state": current_state,
                "conversation_history": agentic_context.get("conversation_history", []),
                "previous_decisions": agentic_context.get("previous_decisions", []),
                "timeout_seconds": node.timeout_seconds or 300,
                "retry_config": node.retry_config or {}
            }
        }
        
        return [("agentic.task.requested", str(run.id), event_payload)]
    
    def _get_topic_for_node_type(self, node_type: str) -> str:
        """Get Kafka topic for node type"""
        topic_mapping = {
            NodeType.AGENTIC_WORKER.value: "agentic.task.requested",
            NodeType.EMAIL_WORKER.value: KafkaTopics.TASK_REQUESTED,
            NodeType.API_CALL_WORKER.value: KafkaTopics.TASK_REQUESTED,
            NodeType.SCHEDULER_WORKER.value: KafkaTopics.TASK_REQUESTED,
            NodeType.HUMAN_TASK.value: KafkaTopics.HUMAN_TASK_CREATED,
        }
        return topic_mapping.get(node_type, KafkaTopics.TASK_REQUESTED)

    def _normalize_node_type(self, node_type: Optional[str]) -> str:
        """Normalize stored node type values to orchestrator constants."""
        if not node_type:
            return ""
        normalized = node_type.replace("_", "-").lower()
        if normalized == "conditional":
            return NodeType.CONDITIONAL_NODE.value
        return normalized

    async def _complete_webhook_listener_node(self, session, run: WorkflowRun, node: Node, node_run: NodeRun, input_data: Dict[str, Any]) -> None:
        """Complete webhook-listener node immediately"""
        # Webhook-listener nodes just pass through the input data
        node_run.status = NodeRunStatus.COMPLETED.value
        node_run.output_data = input_data
        node_run.completed_at = datetime.now(timezone.utc)
        session.add(node_run)
        
        # Emit node completed event to continue workflow
        await self._emit_node_completed_event(session, run, node_run)
    
    async def _emit_node_completed_event(self, session, run: WorkflowRun, node_run: NodeRun) -> None:
        """Emit node completed event"""
        completed_event = {
            "type": EventType.NODE_COMPLETED.value,
            "runId": str(run.id),
            "nodeId": str(node_run.node_id),
            "nodeRunId": str(node_run.id),
            "workflowId": str(run.workflow_id),
            "payload": {
                "input_data": node_run.input_data,
                "output_data": node_run.output_data,
                "status": node_run.status,
                "execution_time_ms": None,
                "error_message": node_run.error_message
            }
        }
        
        await self._emit_events([(KafkaTopics.TASK_COMPLETED, str(run.id), completed_event)])

    async def _execute_conditional_node(
        self,
        session,
        workflow_run: WorkflowRun,
        node: Node,
        node_run: NodeRun,
        input_data: Dict[str, Any]
    ) -> None:
        """Evaluate a conditional node inline and route execution."""
        context = self._build_condition_context(workflow_run, input_data)
        config = node.config or {}
        match_strategy = (config.get("match_strategy") or "first_match").lower()
        rule_results, matched_rule_ids = self._evaluate_conditional_rules(
            node,
            context,
            match_strategy
        )

        if not matched_rule_ids and config.get("default_rule_id"):
            matched_rule_ids = [config["default_rule_id"]]

        output_payload = {
            "matched_rule_ids": matched_rule_ids,
            "match_strategy": match_strategy,
            "rule_results": rule_results,
            "context_snapshot": {
                "input": input_data or {},
                "workflow_input": workflow_run.input_data or {}
            },
            "evaluated_at": datetime.now(timezone.utc).isoformat()
        }

        if not matched_rule_ids:
            output_payload["notes"] = (
                "No conditional rules matched; downstream edges without conditions will be followed."
            )

        await self._finalize_node_completion(
            session,
            workflow_run,
            node_run,
            output_payload,
            node=node
        )

    async def _finalize_node_completion(
        self,
        session,
        workflow_run: WorkflowRun,
        node_run: NodeRun,
        payload: Dict[str, Any],
        node: Optional[Node] = None
    ) -> None:
        """Shared completion handler for both remote and inline node executions."""
        payload = payload or {}
        node_run.status = NodeRunStatus.COMPLETED.value
        node_run.output_data = payload
        node_run.completed_at = datetime.now(timezone.utc)

        if isinstance(node_run.started_at, datetime):
            start_ts = node_run.started_at
            if start_ts.tzinfo is None:
                start_ts = start_ts.replace(tzinfo=timezone.utc)
            elapsed_ms = (datetime.now(timezone.utc) - start_ts).total_seconds() * 1000
            node_run.execution_time_ms = max(int(elapsed_ms), 0)
        elif node_run.execution_time_ms is None:
            node_run.execution_time_ms = 0

        session.add(node_run)

        if node is None:
            node_stmt = select(Node).where(Node.id == node_run.node_id)
            node_result = await session.execute(node_stmt)
            node = node_result.scalar_one_or_none()

        normalized_type = self._normalize_node_type(node.type) if node else ""

        if (
            node
            and normalized_type != NodeType.CONDITIONAL_NODE.value
            and await hitl_manager.check_hitl_conditions(
                str(workflow_run.id),
                payload,
                normalized_type
            )
        ):
            await hitl_manager.create_human_task(
                str(workflow_run.id),
                str(node_run.id),
                "review",
                HITLTrigger.CONFIDENCE_THRESHOLD,
                {
                    "node_id": str(node.id),
                    "node_type": normalized_type,
                    "node_output": payload,
                    "workflow_state": workflow_run.current_state
                },
                priority="medium"
            )
            return

        state = workflow_run.current_state or {}
        history = state.setdefault("history", [])
        history.append(
            {
                "event": EventType.NODE_COMPLETED.value,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "node_id": str(node_run.node_id),
                "output": payload
            }
        )

        execution_mode = state.get("execution_mode", ExecutionMode.DAG.value)
        if execution_mode == ExecutionMode.DAG.value:
            await self._continue_dag_execution(session, workflow_run, node_run)
        elif execution_mode == ExecutionMode.AGENTIC.value:
            await self._continue_agentic_execution(session, workflow_run, node_run)
        else:
            await self._continue_hybrid_execution(session, workflow_run, node_run)

        workflow_run.current_state = state
        session.add(workflow_run)
        await self._create_snapshot(session, str(workflow_run.id), "node_completed")

    def _build_condition_context(
        self,
        workflow_run: WorkflowRun,
        input_data: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Build the data bag that conditional nodes can access."""
        workflow_input = workflow_run.input_data or {}
        current_state = workflow_run.current_state or {}
        merged = dict(workflow_input)
        merged.update(input_data or {})

        return {
            "input": input_data or {},
            "workflow_input": workflow_input,
            "current_state": current_state,
            "run": {
                "id": str(workflow_run.id),
                "status": workflow_run.status,
                "external_ref": workflow_run.external_ref
            },
            "merged": merged
        }

    def _evaluate_conditional_rules(
        self,
        node: Node,
        context: Dict[str, Any],
        match_strategy: str
    ) -> Tuple[List[Dict[str, Any]], List[str]]:
        """Evaluate rule blocks and return detailed results and matches."""
        config = node.config or {}
        rules = config.get("rules", [])
        matched: List[str] = []
        results: List[Dict[str, Any]] = []

        for index, rule in enumerate(rules):
            rule_id = rule.get("id") or f"rule_{index}"
            did_match = self._evaluate_rule(rule, context)

            results.append(
                {
                    "id": rule_id,
                    "label": rule.get("label"),
                    "matched": did_match,
                    "logic": rule.get("logic", "all"),
                    "conditions": rule.get("conditions"),
                    "priority": rule.get("priority")
                }
            )

            if did_match:
                if match_strategy == "first_match":
                    if not matched:
                        matched.append(rule_id)
                else:
                    matched.append(rule_id)

        if not matched:
            fallback = next(
                (
                    rule.get("id") or f"rule_{idx}"
                    for idx, rule in enumerate(rules)
                    if rule.get("default")
                ),
                None
            )
            if fallback:
                matched.append(fallback)

        return results, matched

    def _evaluate_rule(self, rule: Dict[str, Any], context: Dict[str, Any]) -> bool:
        """Evaluate a single rule definition or condition."""
        conditions = rule.get("conditions")
        if not conditions:
            if rule.get("default"):
                return False
            return self._evaluate_condition(rule, context)

        logic = (rule.get("logic") or "all").lower()
        results = [self._evaluate_condition(cond, context) for cond in conditions]

        return any(results) if logic == "any" else all(results)

    def _evaluate_condition(self, condition: Dict[str, Any], context: Dict[str, Any]) -> bool:
        """Evaluate an individual condition clause."""
        operator = (condition.get("operator") or "").lower()

        if operator in {"always", "true"}:
            return True
        if operator in {"never", "false"}:
            return False

        left_spec = condition.get("left")
        if left_spec is None:
            left_spec = condition.get("field")
        right_spec = condition.get("right")
        if right_spec is None:
            right_spec = condition.get("value")

        left = self._resolve_value(left_spec, context)
        right = self._resolve_value(right_spec, context)
        case_insensitive = condition.get("case_insensitive", False)

        if operator == "exists":
            return left is not None
        if operator == "not_exists":
            return left is None

        if case_insensitive and isinstance(left, str):
            left = left.lower()
        if case_insensitive and isinstance(right, str):
            right = right.lower()

        if operator == "equals":
            return left == right
        if operator == "not_equals":
            return left != right
        if operator == "in":
            options = right if isinstance(right, list) else [right]
            return left in options
        if operator == "not_in":
            options = right if isinstance(right, list) else [right]
            return left not in options
        if operator == "contains":
            if isinstance(left, str) and isinstance(right, str):
                return right in left
            if isinstance(left, (list, set, tuple)):
                return right in left
            return False
        if operator == "not_contains":
            if isinstance(left, str) and isinstance(right, str):
                return right not in left
            if isinstance(left, (list, set, tuple)):
                return right not in left
            return True
        if operator in {"greater_than", "gt"}:
            return left is not None and right is not None and left > right
        if operator in {"greater_or_equal", "gte"}:
            return left is not None and right is not None and left >= right
        if operator in {"less_than", "lt"}:
            return left is not None and right is not None and left < right
        if operator in {"less_or_equal", "lte"}:
            return left is not None and right is not None and left <= right
        if operator == "starts_with" and isinstance(left, str) and isinstance(right, str):
            return left.startswith(right)
        if operator == "ends_with" and isinstance(left, str) and isinstance(right, str):
            return left.endswith(right)
        if operator == "matches_regex" and isinstance(left, str) and isinstance(right, str):
            try:
                return re.search(right, left) is not None
            except re.error:
                logger.warning("Invalid regex pattern '%s' in conditional node", right)
                return False

        logger.warning("Unsupported conditional operator '%s'", operator)
        return False

    def _resolve_value(self, spec: Any, context: Dict[str, Any]) -> Any:
        """Resolve dotted references or literal values used in conditions."""
        if isinstance(spec, str):
            template = spec.strip()
            if template.startswith("{{") and template.endswith("}}"):
                template = template[2:-2].strip()
            resolved = self._lookup_context_value(context, template)
            return spec if resolved is None else resolved
        if isinstance(spec, list):
            return [self._resolve_value(item, context) for item in spec]
        if isinstance(spec, dict) and "ref" in spec:
            return self._lookup_context_value(context, spec["ref"])
        return spec

    def _lookup_context_value(self, context: Dict[str, Any], path: Optional[str]) -> Any:
        """Look up a dotted path inside the conditional context."""
        if not path:
            return None
        cursor: Any = context
        for part in path.split("."):
            if isinstance(cursor, dict) and part in cursor:
                cursor = cursor[part]
            else:
                return None
        return cursor
    
    async def _create_human_task(self, session, run: WorkflowRun, node_run: NodeRun, context: Dict[str, Any]) -> None:
        """Create human task for review/approval"""
        task_id = str(uuid.uuid4())
        
        human_task = HumanTask(
            id=task_id,
            run_id=run.id,
            node_run_id=node_run.id,
            task_type=HumanTaskStatus.PENDING.value,
            title=context.get("title", "Review Required"),
            description=context.get("description", "Please review the following information"),
            prompt={
                "context": context,
                "node_output": node_run.output_data,
                "workflow_state": run.current_state
            },
            status=HumanTaskStatus.PENDING.value,
            priority=context.get("priority", "medium")
        )
        session.add(human_task)
        
        # Update node run status
        node_run.status = NodeRunStatus.WAITING.value
        session.add(node_run)
        
        # Update workflow status
        run.status = RunStatus.WAITING.value
        session.add(run)
        
        # Emit human task created event
        event = create_human_task_event(
            EventType.HUMAN_TASK_CREATED,
            str(run.workflow_id),
            str(run.id),
            str(node_run.node_id),
            str(node_run.id),
            task_id,
            payload={
                "task": {
                    "id": task_id,
                    "title": human_task.title,
                    "description": human_task.description,
                    "prompt": human_task.prompt,
                    "priority": human_task.priority
                }
            }
        )
        
        await producer.emit(
            KafkaTopics.HUMAN_TASK_CREATED,
            str(run.id),
            event_to_dict(event)
        )
    
    async def _complete_workflow(self, session, run: WorkflowRun) -> None:
        """Mark workflow as completed"""
        run.status = RunStatus.COMPLETED.value
        run.completed_at = func.now()
        
        state = run.current_state or {}
        state["status"] = RunStatus.COMPLETED.value
        state["completed_at"] = datetime.now(timezone.utc).isoformat()
        state["history"].append({
            "event": KafkaTopics.WORKFLOW_COMPLETED,
            "timestamp": datetime.now(timezone.utc).isoformat()
        })
        
        run.current_state = state
        session.add(run)
        
        # Create final snapshot
        await self._create_snapshot(session, str(run.id), "workflow_completed")
        
        # Emit completion event
        completion_event = create_workflow_event(
            EventType.WORKFLOW_COMPLETED,
            str(run.workflow_id),
            str(run.id),
            payload={
                "workflow_id": str(run.workflow_id),
                "run_id": str(run.id),
                "status": RunStatus.COMPLETED.value,
                "final_state": state
            }
        )
        
        await producer.emit(
            KafkaTopics.WORKFLOW_EVENTS,
            str(run.id),
            event_to_dict(completion_event)
        )
        
        logger.info("Workflow %s completed successfully", run.id)
    
    async def _fail_workflow(self, session, run: WorkflowRun, error_message: str) -> None:
        """Mark workflow as failed"""
        run.status = RunStatus.FAILED.value
        run.error_message = error_message
        
        state = run.current_state or {}
        state["status"] = RunStatus.FAILED.value
        state["error"] = error_message
        state["failed_at"] = datetime.now(timezone.utc).isoformat()
        state["history"].append({
            "event": KafkaTopics.WORKFLOW_FAILED,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "error": error_message
        })
        
        run.current_state = state
        session.add(run)
        
        # Create error snapshot
        await self._create_snapshot(session, str(run.id), "workflow_failed")
        
        logger.error("Workflow %s failed: %s", run.id, error_message)
    
    async def _create_snapshot(self, session, run_id: str, snapshot_type: str) -> None:
        """Create state snapshot for recovery"""
        # Get current workflow run state
        run_stmt = select(WorkflowRun).where(WorkflowRun.id == uuid.UUID(run_id))
        run_result = await session.execute(run_stmt)
        run = run_result.scalar_one_or_none()
        
        if run:
            snapshot = Snapshot(
                id=str(uuid.uuid4()),
                run_id=uuid.UUID(run_id),
                snapshot_data={
                    "workflow_state": run.current_state,
                    "created_at": datetime.now(timezone.utc).isoformat(),
                    "snapshot_type": snapshot_type
                },
                snapshot_type=snapshot_type
            )
            session.add(snapshot)
    
    def _determine_execution_mode(self, workflow: Workflow) -> str:
        """Determine execution mode based on workflow configuration"""
        spec = workflow.spec or {}
        execution_mode = spec.get("execution_mode")
        
        if execution_mode:
            return execution_mode
        
        # Auto-detect based on node types
        # This would require querying nodes, but for now return default
        return ExecutionMode.DAG.value
    
    async def _emit_events(self, events: List[KafkaMessage]) -> None:
        """Emit events to Kafka"""
        for topic, key, value in events:
            await producer.emit(topic, key or "", value)
    
    # Additional event handlers
    async def _handle_task_completed(self, event: Dict[str, Any]) -> None:
        """Handle task completion events"""
        await self._handle_node_completed(event)
    
    async def _handle_agent_completed(self, event: Dict[str, Any]) -> None:
        """Handle agent completion events"""
        await self._handle_node_completed(event)
    
    async def _handle_agentic_task_completed(self, event: Dict[str, Any]) -> None:
        """Handle agentic task completion events"""
        node_run_id = event.get("nodeRunId")
        run_id = event.get("runId")
        
        if not node_run_id or not run_id:
            logger.warning("agentic.task.completed missing identifiers")
            return
        
        async with AsyncSessionLocal() as session:
            async with session.begin():
                # Get node run and workflow run
                node_run = await session.get(NodeRun, uuid.UUID(node_run_id))
                workflow_run = await session.get(WorkflowRun, uuid.UUID(run_id))
                
                if not node_run or not workflow_run:
                    logger.warning("NodeRun %s or WorkflowRun %s not found", node_run_id, run_id)
                    return
                
                # Get the decision from the agentic worker
                payload = event.get("payload", {})
                decision = payload.get("decision", {})
                
                # Update node run with the decision
                node_run.output_data = payload
                node_run.status = NodeRunStatus.COMPLETED.value
                node_run.completed_at = datetime.now(timezone.utc)
                session.add(node_run)
                
                # Log the agentic decision for observability
                logger.info(
                    "Agentic decision: %s (confidence: %.2f) - %s",
                    decision.get("action", "unknown"),
                    decision.get("confidence", 0),
                    decision.get("reasoning", "no reasoning provided")
                )
                
                # Continue execution based on workflow mode
                execution_mode = workflow_run.current_state.get("execution_mode", ExecutionMode.DAG.value)
                
                if execution_mode == ExecutionMode.AGENTIC.value:
                    await self._continue_agentic_execution(session, workflow_run, node_run)
                elif execution_mode == ExecutionMode.HYBRID.value:
                    await self._continue_hybrid_execution(session, workflow_run, node_run)
                else:
                    await self._continue_dag_execution(session, workflow_run, node_run)
    
    async def _handle_human_task_completed(self, event: Dict[str, Any]) -> None:
        """Handle human task completion events"""
        task_id = event.get("taskId")
        response = event.get("payload", {}).get("response", {})
        
        if not task_id:
            logger.warning("human.task.completed missing taskId")
            return
        
        # Use HITL manager to handle completion
        await hitl_manager.complete_human_task(task_id, response)
    
    async def _handle_webhook_received(self, event: Dict[str, Any]) -> None:
        """Handle webhook received events"""
        payload = event.get("payload") or {}
        workflow_id = payload.get("workflow_id")
        
        if workflow_id:
            # Trigger workflow with webhook data
            trigger_event = {
                "type": KafkaTopics.WORKFLOW_TRIGGERED,
                "payload": {
                    "workflow_id": workflow_id,
                    "trigger_type": "webhook",
                    "input_data": payload.get("body", {}),
                    "external_ref": f"webhook-{uuid.uuid4()}"
                }
            }
            await self._handle_workflow_triggered(trigger_event)
    
    async def _handle_scheduled_task_triggered(self, event: Dict[str, Any]) -> None:
        """Handle scheduled task trigger events"""
        payload = event.get("payload") or {}
        run_id = payload.get("runId")
        
        if run_id:
            # Resume workflow execution
            async with AsyncSessionLocal() as session:
                run_stmt = select(WorkflowRun).where(WorkflowRun.id == uuid.UUID(run_id))
                run_result = await session.execute(run_stmt)
                run = run_result.scalar_one_or_none()
                
                if run and run.status == RunStatus.WAITING.value:
                    run.status = RunStatus.RUNNING.value
                    session.add(run)
                    await session.commit()
    
    async def _handle_error_occurred(self, event: Dict[str, Any]) -> None:
        """Handle error events"""
        payload = event.get("payload") or {}
        run_id = payload.get("runId")
        error_message = payload.get("error_message", "Unknown error")
        
        if run_id:
            async with AsyncSessionLocal() as session:
                run_stmt = select(WorkflowRun).where(WorkflowRun.id == uuid.UUID(run_id))
                run_result = await session.execute(run_stmt)
                run = run_result.scalar_one_or_none()
                
                if run:
                    await self._fail_workflow(session, run, error_message)
    
    async def _handle_workflow_replay(self, event: Dict[str, Any]) -> None:
        """Handle workflow replay events"""
        payload = event.get("payload") or {}
        run_id = payload.get("run_id")
        snapshot_id = payload.get("snapshot_id")
        
        if run_id:
            await recovery_manager.replay_workflow(run_id, snapshot_id)
    
    async def _handle_workflow_resumed(self, event: Dict[str, Any]) -> None:
        """Handle workflow resumed events"""
        payload = event.get("payload") or {}
        run_id = payload.get("run_id")
        
        if run_id:
            # Resume workflow execution
            async with AsyncSessionLocal() as session:
                run_stmt = select(WorkflowRun).where(WorkflowRun.id == uuid.UUID(run_id))
                run_result = await session.execute(run_stmt)
                run = run_result.scalar_one_or_none()
                
                if run and run.status in ["paused", "waiting"]:
                    run.status = "running"
                    session.add(run)
                    await session.commit()
                    
                    # Continue execution from current state
                    await self._continue_workflow_execution(session, run, None)
    
    async def _handle_processing_error(self, event: Dict[str, Any], error: Exception) -> None:
        """Handle errors in event processing"""
        logger.exception("Error processing event: %s", event.get("type"))
        
        # Use error handler for comprehensive error management
        context = {
            "event_type": event.get("type"),
            "workflow_id": event.get("workflow_id"),
            "run_id": event.get("runId") or event.get("run_id"),
            "node_id": event.get("nodeId") or event.get("node_id"),
            "event_payload": event
        }
        
        await error_handler.handle_error(error, context)


# Global executor instance
executor = WorkflowExecutor()

# Main entry point for backward compatibility
async def process_event(event: Dict[str, Any]) -> None:
    """Main event processing entry point"""
    await executor.process_event(event)
