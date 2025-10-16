# FILE: services/orchestrator/src/core/observability.py
from __future__ import annotations

import uuid
import json
from typing import Any, Dict, List, Optional, Tuple
from datetime import datetime, timedelta
from enum import Enum

from sqlalchemy import select, and_, or_, func, desc
from sqlalchemy.sql import func

from src.state.db import AsyncSessionLocal
from src.state.models import (
    WorkflowRun, NodeRun, HumanTask, EventLog, Snapshot, ErrorLog,
    Workflow, Node, NodeConnection
)
from src.utils.logger import logger


class MetricsType(Enum):
    EXECUTION_TIME = "execution_time"
    SUCCESS_RATE = "success_rate"
    ERROR_RATE = "error_rate"
    HITL_RATE = "hitl_rate"
    THROUGHPUT = "throughput"


class ObservabilityManager:
    """Comprehensive observability and monitoring system"""
    
    def __init__(self):
        self.metrics_cache = {}
        self.cache_ttl = 300  # 5 minutes
    
    async def get_workflow_execution_history(self, workflow_id: str, limit: int = 50) -> Dict[str, Any]:
        """Get comprehensive execution history for a workflow"""
        
        async with AsyncSessionLocal() as session:
            # Get workflow runs
            runs_stmt = (
                select(WorkflowRun)
                .where(WorkflowRun.workflow_id == uuid.UUID(workflow_id))
                .order_by(desc(WorkflowRun.created_at))
                .limit(limit)
            )
            runs_result = await session.execute(runs_stmt)
            runs = runs_result.scalars().all()
            
            # Get workflow details
            workflow_stmt = select(Workflow).where(Workflow.id == uuid.UUID(workflow_id))
            workflow_result = await session.execute(workflow_stmt)
            workflow = workflow_result.scalar_one_or_none()
            
            if not workflow:
                return {"error": "Workflow not found"}
            
            # Build execution history
            execution_history = []
            
            for run in runs:
                # Get node runs for this workflow run
                node_runs_stmt = (
                    select(NodeRun)
                    .where(NodeRun.run_id == run.id)
                    .order_by(NodeRun.started_at)
                )
                node_runs_result = await session.execute(node_runs_stmt)
                node_runs = node_runs_result.scalars().all()
                
                # Get human tasks for this run
                human_tasks_stmt = (
                    select(HumanTask)
                    .where(HumanTask.run_id == run.id)
                    .order_by(HumanTask.created_at)
                )
                human_tasks_result = await session.execute(human_tasks_stmt)
                human_tasks = human_tasks_result.scalars().all()
                
                # Get events for this run
                events_stmt = (
                    select(EventLog)
                    .where(EventLog.run_id == run.id)
                    .order_by(EventLog.created_at)
                )
                events_result = await session.execute(events_stmt)
                events = events_result.scalars().all()
                
                # Get snapshots for this run
                snapshots_stmt = (
                    select(Snapshot)
                    .where(Snapshot.run_id == run.id)
                    .order_by(Snapshot.created_at)
                )
                snapshots_result = await session.execute(snapshots_stmt)
                snapshots = snapshots_result.scalars().all()
                
                # Get errors for this run
                errors_stmt = (
                    select(ErrorLog)
                    .where(ErrorLog.run_id == run.id)
                    .order_by(ErrorLog.created_at)
                )
                errors_result = await session.execute(errors_stmt)
                errors = errors_result.scalars().all()
                
                run_data = {
                    "run_id": str(run.id),
                    "status": run.status,
                    "external_ref": run.external_ref,
                    "trigger_type": run.trigger_type,
                    "created_at": run.created_at.isoformat(),
                    "started_at": run.started_at.isoformat() if run.started_at else None,
                    "completed_at": run.completed_at.isoformat() if run.completed_at else None,
                    "error_message": run.error_message,
                    "retry_count": run.retry_count,
                    "current_state": run.current_state,
                    "node_runs": [
                        {
                            "node_run_id": str(nr.id),
                            "node_id": str(nr.node_id),
                            "status": nr.status,
                            "started_at": nr.started_at.isoformat() if nr.started_at else None,
                            "completed_at": nr.completed_at.isoformat() if nr.completed_at else None,
                            "execution_time_ms": nr.execution_time_ms,
                            "retry_count": nr.retry_count,
                            "error_message": nr.error_message,
                            "input_data": nr.input_data,
                            "output_data": nr.output_data
                        }
                        for nr in node_runs
                    ],
                    "human_tasks": [
                        {
                            "task_id": str(ht.id),
                            "task_type": ht.task_type,
                            "title": ht.title,
                            "status": ht.status,
                            "priority": ht.priority,
                            "created_at": ht.created_at.isoformat(),
                            "completed_at": ht.completed_at.isoformat() if ht.completed_at else None,
                            "response": ht.response
                        }
                        for ht in human_tasks
                    ],
                    "events": [
                        {
                            "event_id": str(e.id),
                            "event_type": e.event_type,
                            "topic": e.topic,
                            "created_at": e.created_at.isoformat(),
                            "payload": e.payload
                        }
                        for e in events
                    ],
                    "snapshots": [
                        {
                            "snapshot_id": str(s.id),
                            "snapshot_type": s.snapshot_type,
                            "created_at": s.created_at.isoformat(),
                            "snapshot_data": s.snapshot_data
                        }
                        for s in snapshots
                    ],
                    "errors": [
                        {
                            "error_id": str(e.id),
                            "error_type": e.error_type,
                            "error_message": e.error_message,
                            "severity": e.severity,
                            "created_at": e.created_at.isoformat(),
                            "resolved": e.resolved
                        }
                        for e in errors
                    ]
                }
                
                execution_history.append(run_data)
            
            return {
                "workflow_id": workflow_id,
                "workflow_name": workflow.name,
                "workflow_description": workflow.description,
                "total_runs": len(execution_history),
                "execution_history": execution_history
            }
    
    async def get_node_execution_details(self, node_run_id: str) -> Dict[str, Any]:
        """Get detailed execution information for a specific node run"""
        
        async with AsyncSessionLocal() as session:
            # Get node run
            node_run_stmt = select(NodeRun).where(NodeRun.id == uuid.UUID(node_run_id))
            node_run_result = await session.execute(node_run_stmt)
            node_run = node_run_result.scalar_one_or_none()
            
            if not node_run:
                return {"error": "Node run not found"}
            
            # Get node details
            node_stmt = select(Node).where(Node.id == node_run.node_id)
            node_result = await session.execute(node_stmt)
            node = node_result.scalar_one_or_none()
            
            # Get workflow run
            workflow_run_stmt = select(WorkflowRun).where(WorkflowRun.id == node_run.run_id)
            workflow_run_result = await session.execute(workflow_run_stmt)
            workflow_run = workflow_run_result.scalar_one_or_none()
            
            # Get related human tasks
            human_tasks_stmt = (
                select(HumanTask)
                .where(HumanTask.node_run_id == node_run.id)
                .order_by(HumanTask.created_at)
            )
            human_tasks_result = await session.execute(human_tasks_stmt)
            human_tasks = human_tasks_result.scalars().all()
            
            # Get related events
            events_stmt = (
                select(EventLog)
                .where(EventLog.node_id == node_run.node_id)
                .where(EventLog.run_id == node_run.run_id)
                .order_by(EventLog.created_at)
            )
            events_result = await session.execute(events_stmt)
            events = events_result.scalars().all()
            
            # Get related errors
            errors_stmt = (
                select(ErrorLog)
                .where(ErrorLog.node_id == node_run.node_id)
                .where(ErrorLog.run_id == node_run.run_id)
                .order_by(ErrorLog.created_at)
            )
            errors_result = await session.execute(errors_stmt)
            errors = errors_result.scalars().all()
            
            return {
                "node_run_id": str(node_run.id),
                "node_id": str(node_run.node_id),
                "node_name": node.name if node else "Unknown",
                "node_type": node.type if node else "Unknown",
                "run_id": str(node_run.run_id),
                "workflow_id": str(workflow_run.workflow_id) if workflow_run else None,
                "status": node_run.status,
                "started_at": node_run.started_at.isoformat() if node_run.started_at else None,
                "completed_at": node_run.completed_at.isoformat() if node_run.completed_at else None,
                "execution_time_ms": node_run.execution_time_ms,
                "retry_count": node_run.retry_count,
                "error_message": node_run.error_message,
                "input_data": node_run.input_data,
                "output_data": node_run.output_data,
                "human_tasks": [
                    {
                        "task_id": str(ht.id),
                        "task_type": ht.task_type,
                        "title": ht.title,
                        "status": ht.status,
                        "priority": ht.priority,
                        "created_at": ht.created_at.isoformat(),
                        "completed_at": ht.completed_at.isoformat() if ht.completed_at else None,
                        "response": ht.response
                    }
                    for ht in human_tasks
                ],
                "events": [
                    {
                        "event_id": str(e.id),
                        "event_type": e.event_type,
                        "topic": e.topic,
                        "created_at": e.created_at.isoformat(),
                        "payload": e.payload
                    }
                    for e in events
                ],
                "errors": [
                    {
                        "error_id": str(e.id),
                        "error_type": e.error_type,
                        "error_message": e.error_message,
                        "severity": e.severity,
                        "created_at": e.created_at.isoformat(),
                        "resolved": e.resolved
                    }
                    for e in errors
                ]
            }
    
    async def get_workflow_metrics(self, workflow_id: str, time_range_hours: int = 24) -> Dict[str, Any]:
        """Get workflow performance metrics"""
        
        async with AsyncSessionLocal() as session:
            # Calculate time range
            end_time = datetime.utcnow()
            start_time = end_time - timedelta(hours=time_range_hours)
            
            # Get workflow runs in time range
            runs_stmt = (
                select(WorkflowRun)
                .where(WorkflowRun.workflow_id == uuid.UUID(workflow_id))
                .where(WorkflowRun.created_at >= start_time)
                .where(WorkflowRun.created_at <= end_time)
            )
            runs_result = await session.execute(runs_stmt)
            runs = runs_result.scalars().all()
            
            if not runs:
                return {
                    "workflow_id": workflow_id,
                    "time_range_hours": time_range_hours,
                    "total_runs": 0,
                    "metrics": {}
                }
            
            # Calculate metrics
            total_runs = len(runs)
            successful_runs = len([r for r in runs if r.status == "completed"])
            failed_runs = len([r for r in runs if r.status == "failed"])
            running_runs = len([r for r in runs if r.status == "running"])
            waiting_runs = len([r for r in runs if r.status == "waiting"])
            
            # Calculate execution times
            completed_runs = [r for r in runs if r.status == "completed" and r.started_at and r.completed_at]
            execution_times = []
            for run in completed_runs:
                exec_time = (run.completed_at - run.started_at).total_seconds()
                execution_times.append(exec_time)
            
            avg_execution_time = sum(execution_times) / len(execution_times) if execution_times else 0
            min_execution_time = min(execution_times) if execution_times else 0
            max_execution_time = max(execution_times) if execution_times else 0
            
            # Calculate HITL metrics
            hitl_runs_stmt = (
                select(HumanTask)
                .join(WorkflowRun, HumanTask.run_id == WorkflowRun.id)
                .where(WorkflowRun.workflow_id == uuid.UUID(workflow_id))
                .where(HumanTask.created_at >= start_time)
                .where(HumanTask.created_at <= end_time)
            )
            hitl_result = await session.execute(hitl_runs_stmt)
            hitl_tasks = hitl_result.scalars().all()
            
            hitl_rate = len(hitl_tasks) / total_runs if total_runs > 0 else 0
            
            # Calculate throughput (runs per hour)
            throughput = total_runs / time_range_hours
            
            return {
                "workflow_id": workflow_id,
                "time_range_hours": time_range_hours,
                "total_runs": total_runs,
                "successful_runs": successful_runs,
                "failed_runs": failed_runs,
                "running_runs": running_runs,
                "waiting_runs": waiting_runs,
                "success_rate": successful_runs / total_runs if total_runs > 0 else 0,
                "failure_rate": failed_runs / total_runs if total_runs > 0 else 0,
                "hitl_rate": hitl_rate,
                "throughput_per_hour": throughput,
                "execution_time_metrics": {
                    "average_seconds": avg_execution_time,
                    "min_seconds": min_execution_time,
                    "max_seconds": max_execution_time,
                    "total_completed": len(completed_runs)
                }
            }
    
    async def get_system_health(self) -> Dict[str, Any]:
        """Get overall system health metrics"""
        
        async with AsyncSessionLocal() as session:
            # Get recent workflow runs (last hour)
            recent_time = datetime.utcnow() - timedelta(hours=1)
            
            recent_runs_stmt = (
                select(WorkflowRun)
                .where(WorkflowRun.created_at >= recent_time)
            )
            recent_runs_result = await session.execute(recent_runs_stmt)
            recent_runs = recent_runs_result.scalars().all()
            
            # Get pending human tasks
            pending_tasks_stmt = (
                select(HumanTask)
                .where(HumanTask.status == "pending")
            )
            pending_tasks_result = await session.execute(pending_tasks_stmt)
            pending_tasks = pending_tasks_result.scalars().all()
            
            # Get recent errors
            recent_errors_stmt = (
                select(ErrorLog)
                .where(ErrorLog.created_at >= recent_time)
                .where(ErrorLog.resolved == False)
            )
            recent_errors_result = await session.execute(recent_errors_stmt)
            recent_errors = recent_errors_result.scalars().all()
            
            # Get running workflows
            running_workflows_stmt = (
                select(WorkflowRun)
                .where(WorkflowRun.status.in_(["running", "waiting"]))
            )
            running_workflows_result = await session.execute(running_workflows_stmt)
            running_workflows = running_workflows_result.scalars().all()
            
            # Calculate health metrics
            total_recent_runs = len(recent_runs)
            successful_recent_runs = len([r for r in recent_runs if r.status == "completed"])
            failed_recent_runs = len([r for r in recent_runs if r.status == "failed"])
            
            critical_errors = len([e for e in recent_errors if e.severity == "critical"])
            high_errors = len([e for e in recent_errors if e.severity == "high"])
            
            # Determine overall health status
            health_status = "healthy"
            if critical_errors > 0:
                health_status = "critical"
            elif high_errors > 2 or failed_recent_runs > total_recent_runs * 0.2:
                health_status = "warning"
            elif len(pending_tasks) > 10:
                health_status = "degraded"
            
            return {
                "status": health_status,
                "timestamp": datetime.utcnow().isoformat(),
                "metrics": {
                    "recent_runs": {
                        "total": total_recent_runs,
                        "successful": successful_recent_runs,
                        "failed": failed_recent_runs,
                        "success_rate": successful_recent_runs / total_recent_runs if total_recent_runs > 0 else 0
                    },
                    "pending_human_tasks": len(pending_tasks),
                    "running_workflows": len(running_workflows),
                    "recent_errors": {
                        "total": len(recent_errors),
                        "critical": critical_errors,
                        "high": high_errors,
                        "medium": len([e for e in recent_errors if e.severity == "medium"]),
                        "low": len([e for e in recent_errors if e.severity == "low"])
                    }
                }
            }
    
    async def get_workflow_performance_trends(self, workflow_id: str, days: int = 7) -> Dict[str, Any]:
        """Get workflow performance trends over time"""
        
        async with AsyncSessionLocal() as session:
            # Calculate time range
            end_time = datetime.utcnow()
            start_time = end_time - timedelta(days=days)
            
            # Get workflow runs grouped by day
            runs_stmt = (
                select(
                    func.date(WorkflowRun.created_at).label('date'),
                    func.count(WorkflowRun.id).label('total_runs'),
                    func.count(func.case([(WorkflowRun.status == 'completed', 1)])).label('successful_runs'),
                    func.count(func.case([(WorkflowRun.status == 'failed', 1)])).label('failed_runs'),
                    func.avg(
                        func.extract('epoch', WorkflowRun.completed_at - WorkflowRun.started_at)
                    ).label('avg_execution_time')
                )
                .where(WorkflowRun.workflow_id == uuid.UUID(workflow_id))
                .where(WorkflowRun.created_at >= start_time)
                .where(WorkflowRun.created_at <= end_time)
                .group_by(func.date(WorkflowRun.created_at))
                .order_by(func.date(WorkflowRun.created_at))
            )
            
            trends_result = await session.execute(runs_stmt)
            trends = trends_result.fetchall()
            
            return {
                "workflow_id": workflow_id,
                "days": days,
                "trends": [
                    {
                        "date": str(trend.date),
                        "total_runs": trend.total_runs,
                        "successful_runs": trend.successful_runs,
                        "failed_runs": trend.failed_runs,
                        "success_rate": trend.successful_runs / trend.total_runs if trend.total_runs > 0 else 0,
                        "avg_execution_time_seconds": float(trend.avg_execution_time) if trend.avg_execution_time else 0
                    }
                    for trend in trends
                ]
            }
    
    async def create_execution_report(self, run_id: str) -> Dict[str, Any]:
        """Create a comprehensive execution report for a workflow run"""
        
        async with AsyncSessionLocal() as session:
            # Get workflow run
            run_stmt = select(WorkflowRun).where(WorkflowRun.id == uuid.UUID(run_id))
            run_result = await session.execute(run_stmt)
            run = run_result.scalar_one_or_none()
            
            if not run:
                return {"error": "Workflow run not found"}
            
            # Get all related data
            node_runs_stmt = (
                select(NodeRun)
                .where(NodeRun.run_id == run.id)
                .order_by(NodeRun.started_at)
            )
            node_runs_result = await session.execute(node_runs_stmt)
            node_runs = node_runs_result.scalars().all()
            
            human_tasks_stmt = (
                select(HumanTask)
                .where(HumanTask.run_id == run.id)
                .order_by(HumanTask.created_at)
            )
            human_tasks_result = await session.execute(human_tasks_stmt)
            human_tasks = human_tasks_result.scalars().all()
            
            events_stmt = (
                select(EventLog)
                .where(EventLog.run_id == run.id)
                .order_by(EventLog.created_at)
            )
            events_result = await session.execute(events_stmt)
            events = events_result.scalars().all()
            
            errors_stmt = (
                select(ErrorLog)
                .where(ErrorLog.run_id == run.id)
                .order_by(ErrorLog.created_at)
            )
            errors_result = await session.execute(errors_stmt)
            errors = errors_result.scalars().all()
            
            snapshots_stmt = (
                select(Snapshot)
                .where(Snapshot.run_id == run.id)
                .order_by(Snapshot.created_at)
            )
            snapshots_result = await session.execute(snapshots_stmt)
            snapshots = snapshots_result.scalars().all()
            
            # Calculate execution timeline
            timeline = []
            
            # Add workflow start
            timeline.append({
                "timestamp": run.created_at.isoformat(),
                "event": "workflow_started",
                "description": f"Workflow {run.external_ref} started",
                "type": "workflow"
            })
            
            # Add node executions
            for node_run in node_runs:
                if node_run.started_at:
                    timeline.append({
                        "timestamp": node_run.started_at.isoformat(),
                        "event": "node_started",
                        "description": f"Node {node_run.node_id} started",
                        "type": "node",
                        "node_run_id": str(node_run.id)
                    })
                
                if node_run.completed_at:
                    timeline.append({
                        "timestamp": node_run.completed_at.isoformat(),
                        "event": "node_completed",
                        "description": f"Node {node_run.node_id} completed",
                        "type": "node",
                        "node_run_id": str(node_run.id),
                        "status": node_run.status
                    })
            
            # Add human tasks
            for task in human_tasks:
                timeline.append({
                    "timestamp": task.created_at.isoformat(),
                    "event": "human_task_created",
                    "description": f"Human task: {task.title}",
                    "type": "human_task",
                    "task_id": str(task.id)
                })
                
                if task.completed_at:
                    timeline.append({
                        "timestamp": task.completed_at.isoformat(),
                        "event": "human_task_completed",
                        "description": f"Human task completed: {task.title}",
                        "type": "human_task",
                        "task_id": str(task.id)
                    })
            
            # Add errors
            for error in errors:
                timeline.append({
                    "timestamp": error.created_at.isoformat(),
                    "event": "error_occurred",
                    "description": f"Error: {error.error_message}",
                    "type": "error",
                    "severity": error.severity
                })
            
            # Sort timeline by timestamp
            timeline.sort(key=lambda x: x["timestamp"])
            
            return {
                "run_id": str(run.id),
                "workflow_id": str(run.workflow_id),
                "external_ref": run.external_ref,
                "status": run.status,
                "created_at": run.created_at.isoformat(),
                "started_at": run.started_at.isoformat() if run.started_at else None,
                "completed_at": run.completed_at.isoformat() if run.completed_at else None,
                "execution_time_seconds": (
                    (run.completed_at - run.started_at).total_seconds() 
                    if run.started_at and run.completed_at else None
                ),
                "error_message": run.error_message,
                "retry_count": run.retry_count,
                "summary": {
                    "total_nodes": len(node_runs),
                    "completed_nodes": len([nr for nr in node_runs if nr.status == "completed"]),
                    "failed_nodes": len([nr for nr in node_runs if nr.status == "failed"]),
                    "skipped_nodes": len([nr for nr in node_runs if nr.status == "skipped"]),
                    "total_human_tasks": len(human_tasks),
                    "completed_human_tasks": len([ht for ht in human_tasks if ht.status == "completed"]),
                    "total_events": len(events),
                    "total_errors": len(errors),
                    "total_snapshots": len(snapshots)
                },
                "timeline": timeline,
                "current_state": run.current_state
            }


# Global observability manager instance
observability_manager = ObservabilityManager()
