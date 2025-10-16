# FILE: services/orchestrator/src/core/hitl_manager.py
from __future__ import annotations

import uuid
import json
from typing import Any, Dict, List, Optional, Tuple
from datetime import datetime, timedelta
from enum import Enum

from sqlalchemy import select, and_, or_, func
from sqlalchemy.sql import func

from src.state.db import AsyncSessionLocal
from src.state.models import (
    HumanTask, WorkflowRun, NodeRun, Workflow, Node
)
from src.event_bus.producer import producer
from src.utils.logger import logger

# Import shared events
from shared.events import (
    EventType, HumanTaskStatus, HumanTaskType, KafkaTopics,
    create_human_task_event, create_workflow_event
)


class HITLTrigger(Enum):
    MANUAL = "manual"
    CONFIDENCE_THRESHOLD = "confidence_threshold"
    ERROR_CONDITION = "error_condition"
    SCHEDULED = "scheduled"
    CONDITIONAL = "conditional"


class HITLManager:
    """Comprehensive Human-in-the-Loop management system"""
    
    def __init__(self):
        self.task_templates = {
            "approval": {
                "title": "Approval Required",
                "description": "Please review and approve the following action",
                "options": [
                    {"action": "approve", "label": "Approve", "style": "success"},
                    {"action": "reject", "label": "Reject", "style": "danger"},
                    {"action": "modify", "label": "Request Modification", "style": "warning"}
                ]
            },
            "review": {
                "title": "Review Required",
                "description": "Please review the following information",
                "options": [
                    {"action": "continue", "label": "Continue", "style": "success"},
                    {"action": "stop", "label": "Stop", "style": "danger"},
                    {"action": "modify", "label": "Modify", "style": "warning"}
                ]
            },
            "input": {
                "title": "Input Required",
                "description": "Please provide the required information",
                "options": [
                    {"action": "submit", "label": "Submit", "style": "success"},
                    {"action": "skip", "label": "Skip", "style": "secondary"}
                ]
            },
            "error_intervention": {
                "title": "Error Intervention Required",
                "description": "A critical error occurred. Please choose how to proceed",
                "options": [
                    {"action": "retry", "label": "Retry", "style": "warning"},
                    {"action": "skip", "label": "Skip", "style": "secondary"},
                    {"action": "abort", "label": "Abort", "style": "danger"}
                ]
            }
        }
    
    async def create_human_task(self, 
                              run_id: str,
                              node_run_id: Optional[str],
                              task_type: str,
                              trigger: HITLTrigger,
                              context: Dict[str, Any],
                              priority: str = "medium",
                              due_at: Optional[datetime] = None) -> str:
        """Create a human task for HITL intervention"""
        
        task_id = str(uuid.uuid4())
        template = self.task_templates.get(task_type, self.task_templates["review"])
        
        async with AsyncSessionLocal() as session:
            # Get workflow run
            run_stmt = select(WorkflowRun).where(WorkflowRun.id == uuid.UUID(run_id))
            run_result = await session.execute(run_stmt)
            run = run_result.scalar_one_or_none()
            
            if not run:
                logger.error("Workflow run %s not found", run_id)
                return None
            
            # Create human task
            human_task = HumanTask(
                id=task_id,
                run_id=run.id,
                node_run_id=uuid.UUID(node_run_id) if node_run_id else None,
                task_type=task_type,
                title=template["title"],
                description=template["description"],
                prompt={
                    "template": template,
                    "context": context,
                    "trigger": trigger.value,
                    "workflow_state": run.current_state,
                    "node_output": context.get("node_output"),
                    "options": template["options"]
                },
                status=HumanTaskStatus.PENDING.value,
                priority=priority,
                due_at=due_at
            )
            session.add(human_task)
            
            # Update workflow status
            run.status = "waiting"
            session.add(run)
            
            # Update node run status if applicable
            if node_run_id:
                node_run_stmt = select(NodeRun).where(NodeRun.id == uuid.UUID(node_run_id))
                node_run_result = await session.execute(node_run_stmt)
                node_run = node_run_result.scalar_one_or_none()
                
                if node_run:
                    node_run.status = "waiting"
                    session.add(node_run)
            
            await session.commit()
            
            # Emit human task created event
            task_event = create_human_task_event(
                EventType.HUMAN_TASK_CREATED,
                str(run.workflow_id),
                run_id,
                context.get("node_id"),
                node_run_id,
                task_id,
                payload={
                    "task": {
                        "id": task_id,
                        "type": task_type,
                        "title": template["title"],
                        "description": template["description"],
                        "priority": priority,
                        "due_at": due_at.isoformat() if due_at else None,
                        "context": context
                    }
                }
            )
            
            await producer.emit(
                KafkaTopics.HUMAN_TASK_CREATED,
                run_id,
                task_event.__dict__
            )
            
            logger.info("Created HITL task %s for run %s", task_id, run_id)
            return task_id
    
    async def complete_human_task(self, task_id: str, response: Dict[str, Any]) -> None:
        """Complete a human task and continue workflow execution"""
        
        async with AsyncSessionLocal() as session:
            # Get human task
            task_stmt = select(HumanTask).where(HumanTask.id == uuid.UUID(task_id))
            task_result = await session.execute(task_stmt)
            task = task_result.scalar_one_or_none()
            
            if not task:
                logger.error("Human task %s not found", task_id)
                return
            
            # Update task
            task.status = HumanTaskStatus.COMPLETED.value
            task.response = response
            task.completed_at = func.now()
            session.add(task)
            
            # Get associated workflow run
            run_stmt = select(WorkflowRun).where(WorkflowRun.id == task.run_id)
            run_result = await session.execute(run_stmt)
            run = run_result.scalar_one_or_none()
            
            if not run:
                logger.error("Workflow run %s not found", task.run_id)
                return
            
            # Process response based on task type
            action = response.get("action")
            
            if action == "approve":
                await self._handle_approval(session, run, task, response)
            elif action == "reject":
                await self._handle_rejection(session, run, task, response)
            elif action == "modify":
                await self._handle_modification_request(session, run, task, response)
            elif action == "continue":
                await self._handle_continue(session, run, task, response)
            elif action == "stop":
                await self._handle_stop(session, run, task, response)
            elif action == "retry":
                await self._handle_retry(session, run, task, response)
            elif action == "skip":
                await self._handle_skip(session, run, task, response)
            elif action == "abort":
                await self._handle_abort(session, run, task, response)
            else:
                logger.warning("Unknown action %s for task %s", action, task_id)
                await self._handle_continue(session, run, task, response)
            
            await session.commit()
            
            # Emit task completed event
            completion_event = create_human_task_event(
                EventType.HUMAN_TASK_COMPLETED,
                str(run.workflow_id),
                str(run.id),
                str(task.node_run.node_id) if task.node_run else None,
                str(task.node_run.id) if task.node_run else None,
                task_id,
                payload={
                    "response": response,
                    "action": action
                }
            )
            
            await producer.emit(
                KafkaTopics.HUMAN_TASK_COMPLETED,
                str(run.id),
                completion_event.__dict__
            )
    
    async def _handle_approval(self, session, run: WorkflowRun, task: HumanTask, response: Dict[str, Any]) -> None:
        """Handle approval response"""
        logger.info("Task %s approved for run %s", task.id, run.id)
        
        # Resume workflow execution
        run.status = "running"
        session.add(run)
        
        # Update node run if applicable
        if task.node_run:
            task.node_run.status = "completed"
            task.node_run.output_data = response.get("data", {})
            task.node_run.completed_at = func.now()
            session.add(task.node_run)
    
    async def _handle_rejection(self, session, run: WorkflowRun, task: HumanTask, response: Dict[str, Any]) -> None:
        """Handle rejection response"""
        logger.info("Task %s rejected for run %s", task.id, run.id)
        
        # Mark workflow as failed
        run.status = "failed"
        run.error_message = f"Rejected by human: {response.get('reason', 'No reason provided')}"
        run.completed_at = func.now()
        session.add(run)
        
        # Update node run if applicable
        if task.node_run:
            task.node_run.status = "failed"
            task.node_run.error_message = "Rejected by human"
            task.node_run.completed_at = func.now()
            session.add(task.node_run)
    
    async def _handle_modification_request(self, session, run: WorkflowRun, task: HumanTask, response: Dict[str, Any]) -> None:
        """Handle modification request response"""
        logger.info("Task %s modification requested for run %s", task.id, run.id)
        
        # Create new human task for modification
        modification_context = {
            "original_task": task.prompt,
            "modification_request": response.get("modifications", {}),
            "reason": response.get("reason", "Modification requested")
        }
        
        await self.create_human_task(
            str(run.id),
            str(task.node_run.id) if task.node_run else None,
            task.task_type,
            HITLTrigger.MANUAL,
            modification_context,
            priority="high"
        )
    
    async def _handle_continue(self, session, run: WorkflowRun, task: HumanTask, response: Dict[str, Any]) -> None:
        """Handle continue response"""
        logger.info("Task %s continued for run %s", task.id, run.id)
        
        # Resume workflow execution
        run.status = "running"
        session.add(run)
        
        # Update node run if applicable
        if task.node_run:
            task.node_run.status = "completed"
            task.node_run.output_data = response.get("data", {})
            task.node_run.completed_at = func.now()
            session.add(task.node_run)
    
    async def _handle_stop(self, session, run: WorkflowRun, task: HumanTask, response: Dict[str, Any]) -> None:
        """Handle stop response"""
        logger.info("Task %s stopped for run %s", task.id, run.id)
        
        # Mark workflow as stopped
        run.status = "stopped"
        run.error_message = f"Stopped by human: {response.get('reason', 'No reason provided')}"
        run.completed_at = func.now()
        session.add(run)
    
    async def _handle_retry(self, session, run: WorkflowRun, task: HumanTask, response: Dict[str, Any]) -> None:
        """Handle retry response"""
        logger.info("Task %s retry requested for run %s", task.id, run.id)
        
        # Reset node run for retry
        if task.node_run:
            task.node_run.status = "pending"
            task.node_run.output_data = None
            task.node_run.error_message = None
            task.node_run.retry_count = (task.node_run.retry_count or 0) + 1
            task.node_run.started_at = None
            task.node_run.completed_at = None
            session.add(task.node_run)
        
        # Resume workflow execution
        run.status = "running"
        session.add(run)
    
    async def _handle_skip(self, session, run: WorkflowRun, task: HumanTask, response: Dict[str, Any]) -> None:
        """Handle skip response"""
        logger.info("Task %s skipped for run %s", task.id, run.id)
        
        # Mark node run as skipped
        if task.node_run:
            task.node_run.status = "skipped"
            task.node_run.output_data = response.get("data", {})
            task.node_run.completed_at = func.now()
            session.add(task.node_run)
        
        # Resume workflow execution
        run.status = "running"
        session.add(run)
    
    async def _handle_abort(self, session, run: WorkflowRun, task: HumanTask, response: Dict[str, Any]) -> None:
        """Handle abort response"""
        logger.info("Task %s aborted for run %s", task.id, run.id)
        
        # Mark workflow as aborted
        run.status = "aborted"
        run.error_message = f"Aborted by human: {response.get('reason', 'No reason provided')}"
        run.completed_at = func.now()
        session.add(run)
    
    async def check_hitl_conditions(self, run_id: str, node_output: Dict[str, Any], node_type: str) -> bool:
        """Check if HITL intervention is needed based on conditions"""
        
        async with AsyncSessionLocal() as session:
            # Get workflow run and workflow
            run_stmt = select(WorkflowRun).where(WorkflowRun.id == uuid.UUID(run_id))
            run_result = await session.execute(run_stmt)
            run = run_result.scalar_one_or_none()
            
            if not run:
                return False
            
            workflow_stmt = select(Workflow).where(Workflow.id == run.workflow_id)
            workflow_result = await session.execute(workflow_stmt)
            workflow = workflow_result.scalar_one_or_none()
            
            if not workflow:
                return False
            
            # Check HITL conditions from workflow spec
            spec = workflow.spec or {}
            hitl_config = spec.get("hitl_config", {})
            
            # Check confidence threshold
            if hitl_config.get("confidence_threshold"):
                confidence = node_output.get("confidence", 1.0)
                threshold = hitl_config["confidence_threshold"]
                if confidence < threshold:
                    logger.info("Confidence %f below threshold %f, triggering HITL", confidence, threshold)
                    return True
            
            # Check custom conditions
            conditions = hitl_config.get("conditions", [])
            for condition in conditions:
                if self._evaluate_condition(condition, node_output):
                    logger.info("Custom condition met, triggering HITL")
                    return True
            
            return False
    
    def _evaluate_condition(self, condition: Dict[str, Any], node_output: Dict[str, Any]) -> bool:
        """Evaluate a custom HITL condition"""
        condition_type = condition.get("type")
        
        if condition_type == "field_value":
            field = condition.get("field")
            operator = condition.get("operator", "equals")
            value = condition.get("value")
            
            actual_value = node_output.get(field)
            
            if operator == "equals":
                return actual_value == value
            elif operator == "not_equals":
                return actual_value != value
            elif operator == "greater_than":
                return actual_value > value
            elif operator == "less_than":
                return actual_value < value
            elif operator == "contains":
                return value in str(actual_value)
        
        elif condition_type == "expression":
            # Simple expression evaluation (in production, use a proper evaluator)
            expression = condition.get("expression", "")
            try:
                # This is a simplified evaluator
                if "confidence <" in expression:
                    threshold = float(expression.split("<")[1].strip())
                    confidence = node_output.get("confidence", 1.0)
                    return confidence < threshold
            except Exception as exc:
                logger.warning("Error evaluating condition %s: %s", expression, exc)
                return False
        
        return False
    
    async def get_pending_tasks(self, user_id: Optional[str] = None, priority: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get pending human tasks"""
        
        async with AsyncSessionLocal() as session:
            stmt = select(HumanTask).where(HumanTask.status == HumanTaskStatus.PENDING.value)
            
            if priority:
                stmt = stmt.where(HumanTask.priority == priority)
            
            stmt = stmt.order_by(HumanTask.created_at.desc())
            
            result = await session.execute(stmt)
            tasks = result.scalars().all()
            
            return [
                {
                    "id": str(task.id),
                    "type": task.task_type,
                    "title": task.title,
                    "description": task.description,
                    "priority": task.priority,
                    "created_at": task.created_at.isoformat(),
                    "due_at": task.due_at.isoformat() if task.due_at else None,
                    "workflow_id": str(task.run.workflow_id),
                    "run_id": str(task.run_id),
                    "node_id": str(task.node_run.node_id) if task.node_run else None,
                    "context": task.prompt
                }
                for task in tasks
            ]
    
    async def escalate_task(self, task_id: str, reason: str) -> None:
        """Escalate a human task"""
        
        async with AsyncSessionLocal() as session:
            task_stmt = select(HumanTask).where(HumanTask.id == uuid.UUID(task_id))
            task_result = await session.execute(task_stmt)
            task = task_result.scalar_one_or_none()
            
            if task:
                task.priority = "urgent"
                task.prompt = {
                    **task.prompt,
                    "escalation": {
                        "reason": reason,
                        "escalated_at": datetime.utcnow().isoformat()
                    }
                }
                session.add(task)
                await session.commit()
                
                logger.info("Escalated task %s: %s", task_id, reason)


# Global HITL manager instance
hitl_manager = HITLManager()
