# FILE: services/orchestrator/src/core/error_handler.py
from __future__ import annotations

import uuid
import json
import time
import traceback
from typing import Any, Dict, List, Optional, Tuple
from datetime import datetime, timedelta
from enum import Enum

from sqlalchemy import select, and_, or_, func
from sqlalchemy.sql import func

from src.state.db import AsyncSessionLocal
from src.state.models import (
    WorkflowRun, NodeRun, HumanTask, EventLog, Snapshot, ErrorLog
)
from src.event_bus.producer import producer
from src.utils.logger import logger
from src.shared.events import event_to_dict

# Import shared events
from shared.events import (
    EventType, KafkaTopics, create_error_event, create_workflow_event
)


class ErrorSeverity(Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class RecoveryStrategy(Enum):
    RETRY = "retry"
    SKIP = "skip"
    PAUSE = "pause"
    FAIL = "fail"
    HUMAN_INTERVENTION = "human_intervention"


class ErrorHandler:
    """Comprehensive error handling and recovery system"""
    
    def __init__(self):
        self.retry_configs = {
            "default": {
                "max_retries": 3,
                "backoff_factor": 2,
                "initial_delay": 1,
                "max_delay": 60
            },
            "api_call": {
                "max_retries": 5,
                "backoff_factor": 2,
                "initial_delay": 2,
                "max_delay": 120
            },
            "agentic": {
                "max_retries": 2,
                "backoff_factor": 1.5,
                "initial_delay": 5,
                "max_delay": 30
            }
        }
    
    async def handle_error(self, error: Exception, context: Dict[str, Any]) -> None:
        """Main error handling entry point"""
        try:
            # Log error to database
            error_id = await self._log_error(error, context)
            
            # Determine error severity
            severity = self._determine_severity(error, context)
            
            # Determine recovery strategy
            strategy = await self._determine_recovery_strategy(error, context, severity)
            
            # Execute recovery strategy
            await self._execute_recovery_strategy(strategy, error, context, error_id)
            
        except Exception as recovery_error:
            logger.exception("Error in error handling: %s", recovery_error)
            await self._handle_critical_error(recovery_error, context)
    
    async def _log_error(self, error: Exception, context: Dict[str, Any]) -> str:
        """Log error to database"""
        error_id = str(uuid.uuid4())
        
        async with AsyncSessionLocal() as session:
            error_log = ErrorLog(
                id=error_id,
                error_type=type(error).__name__,
                error_message=str(error),
                stack_trace=traceback.format_exc(),
                context=context,
                severity=self._determine_severity(error, context).value,
                created_at=func.now()
            )
            session.add(error_log)
            await session.commit()
        
        return error_id
    
    def _determine_severity(self, error: Exception, context: Dict[str, Any]) -> ErrorSeverity:
        """Determine error severity based on error type and context"""
        error_type = type(error).__name__
        
        # Critical errors
        if error_type in ["DatabaseError", "ConnectionError", "TimeoutError"]:
            return ErrorSeverity.CRITICAL
        
        # High severity errors
        if error_type in ["ValueError", "KeyError", "AttributeError"]:
            return ErrorSeverity.HIGH
        
        # Medium severity errors
        if error_type in ["HTTPError", "APIError", "ValidationError"]:
            return ErrorSeverity.MEDIUM
        
        # Low severity errors
        return ErrorSeverity.LOW
    
    async def _determine_recovery_strategy(self, error: Exception, context: Dict[str, Any], 
                                        severity: ErrorSeverity) -> RecoveryStrategy:
        """Determine recovery strategy based on error and context"""
        error_type = type(error).__name__
        run_id = context.get("run_id")
        node_id = context.get("node_id")
        
        # Get current retry count
        retry_count = await self._get_retry_count(run_id, node_id)
        
        # Critical errors - pause for human intervention
        if severity == ErrorSeverity.CRITICAL:
            return RecoveryStrategy.HUMAN_INTERVENTION
        
        # Check if max retries exceeded
        max_retries = self._get_max_retries(context.get("node_type", "default"))
        if retry_count >= max_retries:
            return RecoveryStrategy.HUMAN_INTERVENTION
        
        # Retryable errors
        if error_type in ["ConnectionError", "TimeoutError", "HTTPError"]:
            return RecoveryStrategy.RETRY
        
        # Non-retryable errors
        if error_type in ["ValueError", "KeyError", "ValidationError"]:
            return RecoveryStrategy.SKIP
        
        # Default to retry
        return RecoveryStrategy.RETRY
    
    async def _execute_recovery_strategy(self, strategy: RecoveryStrategy, error: Exception, 
                                       context: Dict[str, Any], error_id: str) -> None:
        """Execute the determined recovery strategy"""
        run_id = context.get("run_id")
        node_id = context.get("node_id")
        
        if strategy == RecoveryStrategy.RETRY:
            await self._retry_execution(run_id, node_id, error, context)
        
        elif strategy == RecoveryStrategy.SKIP:
            await self._skip_node(run_id, node_id, error, context)
        
        elif strategy == RecoveryStrategy.PAUSE:
            await self._pause_workflow(run_id, error, context)
        
        elif strategy == RecoveryStrategy.FAIL:
            await self._fail_workflow(run_id, error, context)
        
        elif strategy == RecoveryStrategy.HUMAN_INTERVENTION:
            await self._create_human_intervention_task(run_id, node_id, error, context, error_id)
    
    async def _retry_execution(self, run_id: str, node_id: str, error: Exception, context: Dict[str, Any]) -> None:
        """Retry node execution with exponential backoff"""
        retry_count = await self._get_retry_count(run_id, node_id)
        node_type = context.get("node_type", "default")
        
        # Calculate delay
        config = self.retry_configs.get(node_type, self.retry_configs["default"])
        delay = min(
            config["initial_delay"] * (config["backoff_factor"] ** retry_count),
            config["max_delay"]
        )
        
        logger.info("Retrying node %s in %d seconds (attempt %d)", node_id, delay, retry_count + 1)
        
        # Schedule retry
        retry_event = {
            "type": "node.retry",
            "payload": {
                "run_id": run_id,
                "node_id": node_id,
                "retry_count": retry_count + 1,
                "delay_seconds": delay,
                "error": str(error),
                "context": context
            }
        }
        
        # Emit retry event with delay
        await producer.emit(
            KafkaTopics.SCHEDULED_TASK_TRIGGERED,
            run_id,
            retry_event
        )
    
    async def _skip_node(self, run_id: str, node_id: str, error: Exception, context: Dict[str, Any]) -> None:
        """Skip failed node and continue workflow"""
        logger.warning("Skipping failed node %s in run %s", node_id, run_id)
        
        async with AsyncSessionLocal() as session:
            # Update node run status
            node_run_stmt = select(NodeRun).where(
                and_(
                    NodeRun.run_id == uuid.UUID(run_id),
                    NodeRun.node_id == uuid.UUID(node_id)
                )
            )
            node_run_result = await session.execute(node_run_stmt)
            node_run = node_run_result.scalar_one_or_none()
            
            if node_run:
                node_run.status = "skipped"
                node_run.error_message = str(error)
                node_run.completed_at = func.now()
                session.add(node_run)
                
                # Continue workflow execution
                await self._continue_workflow_after_skip(session, run_id, node_run)
                await session.commit()
    
    async def _pause_workflow(self, run_id: str, error: Exception, context: Dict[str, Any]) -> None:
        """Pause workflow for manual intervention"""
        logger.warning("Pausing workflow %s due to error", run_id)
        
        async with AsyncSessionLocal() as session:
            run_stmt = select(WorkflowRun).where(WorkflowRun.id == uuid.UUID(run_id))
            run_result = await session.execute(run_stmt)
            run = run_result.scalar_one_or_none()
            
            if run:
                run.status = "paused"
                run.error_message = str(error)
                session.add(run)
                await session.commit()
                
                # Emit pause event
                pause_event = create_workflow_event(
                    EventType.WORKFLOW_PAUSED,
                    str(run.workflow_id),
                    run_id,
                    payload={
                        "reason": "error",
                        "error": str(error),
                        "context": context
                    }
                )
                
                await producer.emit(
                    KafkaTopics.WORKFLOW_EVENTS,
                    run_id,
                    pause_event.__dict__
                )
    
    async def _fail_workflow(self, run_id: str, error: Exception, context: Dict[str, Any]) -> None:
        """Mark workflow as failed"""
        logger.error("Failing workflow %s due to error", run_id)
        
        async with AsyncSessionLocal() as session:
            run_stmt = select(WorkflowRun).where(WorkflowRun.id == uuid.UUID(run_id))
            run_result = await session.execute(run_stmt)
            run = run_result.scalar_one_or_none()
            
            if run:
                run.status = "failed"
                run.error_message = str(error)
                run.completed_at = func.now()
                session.add(run)
                await session.commit()
                
                # Emit failure event
                failure_event = create_workflow_event(
                    EventType.WORKFLOW_FAILED,
                    str(run.workflow_id),
                    run_id,
                    payload={
                        "error": str(error),
                        "context": context
                    }
                )
                
                await producer.emit(
                    KafkaTopics.WORKFLOW_EVENTS,
                    run_id,
                    failure_event.__dict__
                )
    
    async def _create_human_intervention_task(self, run_id: str, node_id: str, error: Exception, 
                                           context: Dict[str, Any], error_id: str) -> None:
        """Create human intervention task for critical errors"""
        logger.warning("Creating human intervention task for run %s", run_id)
        
        async with AsyncSessionLocal() as session:
            # Get workflow run
            run_stmt = select(WorkflowRun).where(WorkflowRun.id == uuid.UUID(run_id))
            run_result = await session.execute(run_stmt)
            run = run_result.scalar_one_or_none()
            
            if not run:
                return
            
            # Create human task
            task_id = str(uuid.uuid4())
            human_task = HumanTask(
                id=task_id,
                run_id=run.id,
                node_run_id=context.get("node_run_id"),
                task_type="error_intervention",
                title="Critical Error - Manual Intervention Required",
                description=f"Workflow encountered a critical error: {str(error)}",
                prompt={
                    "error_type": type(error).__name__,
                    "error_message": str(error),
                    "error_id": error_id,
                    "context": context,
                    "options": [
                        {"action": "retry", "label": "Retry Failed Node"},
                        {"action": "skip", "label": "Skip Failed Node"},
                        {"action": "restart", "label": "Restart Workflow"},
                        {"action": "abort", "label": "Abort Workflow"}
                    ]
                },
                status="pending",
                priority="urgent"
            )
            session.add(human_task)
            
            # Update workflow status
            run.status = "waiting"
            session.add(run)
            
            await session.commit()
            
            # Emit human task created event
            task_event = {
                "type": KafkaTopics.HUMAN_TASK_CREATED,
                "payload": {
                    "task_id": task_id,
                    "run_id": run_id,
                    "node_id": node_id,
                    "task_type": "error_intervention",
                    "priority": "urgent",
                    "error_context": {
                        "error_id": error_id,
                        "error": str(error),
                        "context": context
                    }
                }
            }
            
            await producer.emit(
                KafkaTopics.HUMAN_TASK_CREATED,
                run_id,
                task_event
            )
    
    async def _get_retry_count(self, run_id: str, node_id: str) -> int:
        """Get current retry count for node"""
        # Return 0 if run_id or node_id is None or empty
        if not run_id or not node_id:
            return 0
            
        try:
            async with AsyncSessionLocal() as session:
                node_run_stmt = select(NodeRun).where(
                    and_(
                        NodeRun.run_id == uuid.UUID(run_id),
                        NodeRun.node_id == uuid.UUID(node_id)
                    )
                )
                node_run_result = await session.execute(node_run_stmt)
                node_run = node_run_result.scalar_one_or_none()
                
                return node_run.retry_count if node_run else 0
        except (ValueError, TypeError):
            # Invalid UUID format
            return 0
    
    def _get_max_retries(self, node_type: str) -> int:
        """Get max retries for node type"""
        config = self.retry_configs.get(node_type, self.retry_configs["default"])
        return config["max_retries"]
    
    async def _continue_workflow_after_skip(self, session, run_id: str, skipped_node_run: NodeRun) -> None:
        """Continue workflow execution after skipping a node"""
        # This would integrate with the enhanced orchestrator
        # For now, we'll emit a continue event
        continue_event = {
            "type": "workflow.continue",
            "payload": {
                "run_id": run_id,
                "skipped_node_id": str(skipped_node_run.node_id),
                "reason": "node_skipped"
            }
        }
        
        await producer.emit(
            KafkaTopics.WORKFLOW_EVENTS,
            run_id,
            continue_event
        )
    
    async def _handle_critical_error(self, error: Exception, context: Dict[str, Any]) -> None:
        """Handle critical errors in the error handling system itself"""
        logger.critical("Critical error in error handling system: %s", error)
        
        # Emit critical error event
        critical_event = create_error_event(
            EventType.ERROR_OCCURRED,
            context.get("workflow_id", "unknown"),
            context.get("run_id", "unknown"),
            error_message=f"Critical error in error handling: {str(error)}",
            payload={
                "original_context": context,
                "critical_error": True
            }
        )
        
        await producer.emit(
            KafkaTopics.ERROR_EVENTS,
            context.get("run_id", "unknown"),
            event_to_dict(critical_event)
        )


class RecoveryManager:
    """Manages workflow recovery and replay operations"""
    
    def __init__(self):
        self.error_handler = ErrorHandler()
    
    async def replay_workflow(self, run_id: str, snapshot_id: Optional[str] = None) -> None:
        """Replay workflow from a specific snapshot or beginning"""
        async with AsyncSessionLocal() as session:
            # Get workflow run
            run_stmt = select(WorkflowRun).where(WorkflowRun.id == uuid.UUID(run_id))
            run_result = await session.execute(run_stmt)
            run = run_result.scalar_one_or_none()
            
            if not run:
                logger.error("Workflow run %s not found for replay", run_id)
                return
            
            # Restore from snapshot if provided
            if snapshot_id:
                await self._restore_from_snapshot(session, run, snapshot_id)
            else:
                await self._reset_workflow_run(session, run)
            
            # Emit replay event
            replay_event = create_workflow_event(
                EventType.WORKFLOW_RESUMED,
                str(run.workflow_id),
                run_id,
                payload={
                    "replay": True,
                    "snapshot_id": snapshot_id
                }
            )
            
            await producer.emit(
                KafkaTopics.WORKFLOW_EVENTS,
                run_id,
                replay_event.__dict__
            )
    
    async def _restore_from_snapshot(self, session, run: WorkflowRun, snapshot_id: str) -> None:
        """Restore workflow state from snapshot"""
        snapshot_stmt = select(Snapshot).where(Snapshot.id == uuid.UUID(snapshot_id))
        snapshot_result = await session.execute(snapshot_stmt)
        snapshot = snapshot_result.scalar_one_or_none()
        
        if snapshot:
            run.current_state = snapshot.snapshot_data.get("workflow_state")
            run.status = "running"
            session.add(run)
            
            logger.info("Restored workflow %s from snapshot %s", run.id, snapshot_id)
    
    async def _reset_workflow_run(self, session, run: WorkflowRun) -> None:
        """Reset workflow run to initial state"""
        # Reset node runs
        node_runs_stmt = select(NodeRun).where(NodeRun.run_id == run.id)
        node_runs_result = await session.execute(node_runs_stmt)
        node_runs = node_runs_result.scalars().all()
        
        for node_run in node_runs:
            node_run.status = "pending"
            node_run.output_data = None
            node_run.error_message = None
            node_run.retry_count = 0
            node_run.started_at = None
            node_run.completed_at = None
            session.add(node_run)
        
        # Reset workflow run
        run.status = "running"
        run.error_message = None
        run.completed_at = None
        run.retry_count = 0
        
        # Reset state
        state = run.current_state or {}
        state["status"] = "running"
        state["history"] = [
            {
                "event": "workflow.replay",
                "timestamp": datetime.utcnow().isoformat(),
                "reason": "manual_replay"
            }
        ]
        run.current_state = state
        session.add(run)
        
        logger.info("Reset workflow %s for replay", run.id)
    
    async def create_checkpoint(self, run_id: str, checkpoint_type: str = "manual") -> str:
        """Create a checkpoint snapshot"""
        snapshot_id = str(uuid.uuid4())
        
        async with AsyncSessionLocal() as session:
            # Get current workflow state
            run_stmt = select(WorkflowRun).where(WorkflowRun.id == uuid.UUID(run_id))
            run_result = await session.execute(run_stmt)
            run = run_result.scalar_one_or_none()
            
            if run:
                snapshot = Snapshot(
                    id=snapshot_id,
                    run_id=run.id,
                    snapshot_data={
                        "workflow_state": run.current_state,
                        "created_at": datetime.utcnow().isoformat(),
                        "checkpoint_type": checkpoint_type
                    },
                    snapshot_type=checkpoint_type
                )
                session.add(snapshot)
                await session.commit()
                
                logger.info("Created checkpoint %s for workflow %s", snapshot_id, run_id)
        
        return snapshot_id


# Global instances
error_handler = ErrorHandler()
recovery_manager = RecoveryManager()
