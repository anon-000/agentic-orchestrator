from __future__ import annotations

import uuid
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import select
from sqlalchemy.sql import func

from src.config import settings
from src.event_bus.producer import producer
from src.state.db import AsyncSessionLocal
from src.state.models import HumanTask, Node, NodeRun, Workflow, WorkflowRun
from src.utils.logger import logger

SALES_WORKFLOW_ID = uuid.UUID(settings.SALES_DISCOVERY_WORKFLOW_ID)
SALES_NODE_IDS = {
    key: uuid.UUID(value)
    for key, value in settings.SALES_DISCOVERY_NODE_IDS.items()
}
CONFIDENCE_THRESHOLD = settings.AGENT_CONFIDENCE_THRESHOLD

KafkaMessage = Tuple[str, Optional[str], Dict[str, Any]]


async def process_event(event: Dict[str, Any]) -> None:
    event_type = event.get("type")
    logger.info("Processing event type=%s", event_type)

    if event_type == settings.LEAD_SUBMITTED_TOPIC:
        await _handle_lead_submitted(event)
    elif event_type == settings.AGENT_COMPLETED_TOPIC:
        await _handle_agent_completed(event)
    elif event_type == settings.HUMAN_INPUT_COMPLETED_TOPIC:
        await _handle_human_completed(event)
    elif event_type == settings.TASK_COMPLETED_TOPIC:
        await _handle_task_completed(event)
    elif event_type == settings.USER_BOOKED_EVENT_TOPIC:
        await _handle_user_booked(event)
    elif event_type == "workflow.triggered":
        await _handle_workflow_triggered(event)
    else:
        logger.warning("Unhandled event type: %s", event_type)


async def _handle_lead_submitted(event: Dict[str, Any]) -> None:
    payload = event.get("payload") or {}
    lead_id = payload.get("lead_id")

    if not lead_id:
        logger.warning("lead.submitted missing lead_id, skipping")
        return

    events_to_emit: List[KafkaMessage] = []

    async with AsyncSessionLocal() as session:
        async with session.begin():
            workflow = await session.get(Workflow, SALES_WORKFLOW_ID)
            if not workflow:
                logger.error(
                    "Workflow %s not found – seed data missing?",
                    SALES_WORKFLOW_ID,
                )
                return

            existing_stmt = (
                select(WorkflowRun)
                .where(WorkflowRun.workflow_id == SALES_WORKFLOW_ID)
                .where(WorkflowRun.external_ref == lead_id)
                .where(WorkflowRun.status.in_(["running", "waiting"]))
            )
            result = await session.execute(existing_stmt)
            if result.scalars().first():
                logger.info(
                    "Active run already exists for lead %s; ignoring duplicate event",
                    lead_id,
                )
                return

            run = WorkflowRun(
                id=uuid.uuid4(),
                workflow_id=SALES_WORKFLOW_ID,
                status="running",
                external_ref=lead_id,
                current_state={
                    "status": "running",
                    "lead": payload,
                    "history": [
                        {
                            "event": "lead.submitted",
                            "payload": payload,
                        }
                    ],
                },
            )
            session.add(run)
            await session.flush()

            agent_node = await session.get(
                Node, SALES_NODE_IDS["agent_classify_intent"]
            )
            if not agent_node:
                logger.error(
                    "Agent node %s missing – seed data incomplete",
                    SALES_NODE_IDS["agent_classify_intent"],
                )
                return

            events_to_emit.extend(
                await _enqueue_agent_reasoning(session, run, agent_node, payload)
            )

    await _emit(events_to_emit)


async def _handle_agent_completed(event: Dict[str, Any]) -> None:
    node_run_id = event.get("nodeRunId") or event.get("node_run_id")
    run_id = event.get("runId")
    payload = event.get("payload") or {}

    if not node_run_id or not run_id:
        logger.warning("agent.completed missing identifiers, skipping")
        return

    events_to_emit: List[KafkaMessage] = []

    async with AsyncSessionLocal() as session:
        async with session.begin():
            node_run = await session.get(NodeRun, uuid.UUID(node_run_id))
            if not node_run:
                logger.warning(
                    "NodeRun %s not found for agent result", node_run_id
                )
                return

            workflow_run = await session.get(WorkflowRun, node_run.run_id)
            if not workflow_run:
                logger.warning(
                    "WorkflowRun %s missing for agent result", node_run.run_id
                )
                return

            node_run.output = payload
            node_run.status = "completed"
            session.add(node_run)

            state = workflow_run.current_state or {}
            _append_history(
                state,
                {
                    "event": "agent.reasoning.completed",
                    "node_id": str(node_run.node_id),
                    "output": payload,
                },
            )
            state["agent"] = {
                "status": "completed",
                "output": payload,
                "node_run_id": node_run_id,
            }
            workflow_run.current_state = state

            confidence = float(payload.get("confidence", 0.0) or 0.0)
            message = payload.get("message")
            lead = state.get("lead") or {}

            if not message:
                fallback_name = lead.get("name") or lead.get("contact") or "there"
                message = f"Hi {fallback_name}, thanks for reaching out!"

            if confidence < CONFIDENCE_THRESHOLD or payload.get(
                "recommend_next_action"
            ) in {"human_review", "human_review_required"}:
                human_node = await session.get(
                    Node, SALES_NODE_IDS["human_review"]
                )
                if not human_node:
                    logger.error(
                        "Human review node %s missing",
                        SALES_NODE_IDS["human_review"],
                    )
                    return
                events_to_emit.extend(
                    await _enqueue_human_review(
                        session=session,
                        run=workflow_run,
                        node=human_node,
                        agent_output=payload,
                    )
                )
            else:
                email_node = await session.get(
                    Node, SALES_NODE_IDS["send_email"]
                )
                if not email_node:
                    logger.error(
                        "Email node %s missing",
                        SALES_NODE_IDS["send_email"],
                    )
                    return

                email_payload = {
                    "body": message,
                    "subject": payload.get("subject"),
                    "agent_confidence": confidence,
                }
                events_to_emit.extend(
                    await _enqueue_task_node(
                        session=session,
                        run=workflow_run,
                        node=email_node,
                        input_payload={
                            "lead": lead,
                            "agent": payload,
                        },
                        task_payload=email_payload,
                    )
                )

    await _emit(events_to_emit)


async def _handle_human_completed(event: Dict[str, Any]) -> None:
    task_id = event.get("taskId")
    payload = event.get("payload") or {}
    response = payload.get("response") or {}

    if not task_id:
        logger.warning("human.input.completed missing taskId")
        return

    events_to_emit: List[KafkaMessage] = []

    async with AsyncSessionLocal() as session:
        async with session.begin():
            task = await session.get(HumanTask, uuid.UUID(task_id))
            if not task:
                logger.warning("HumanTask %s not found", task_id)
                return

            node_run = await session.get(NodeRun, task.node_run_id)
            workflow_run = await session.get(WorkflowRun, task.run_id)
            if not node_run or not workflow_run:
                logger.warning(
                    "Missing node_run or workflow_run for human task %s",
                    task_id,
                )
                return

            task.response = response
            task.status = "completed"
            task.completed_at = func.now()
            session.add(task)

            node_run.output = response
            node_run.status = "completed"
            session.add(node_run)

            state = workflow_run.current_state or {}
            _append_history(
                state,
                {
                    "event": "human.input.completed",
                    "node_id": str(node_run.node_id),
                    "output": response,
                },
            )
            state["human"] = {
                "status": "completed",
                "task_id": task_id,
                "response": response,
            }
            workflow_run.current_state = state

            final_message = (
                response.get("final_message")
                or response.get("message")
                or (response.get("response") or {}).get("message")
            )
            lead = state.get("lead") or {}

            email_node = await session.get(
                Node, SALES_NODE_IDS["send_email"]
            )
            if not email_node:
                logger.error(
                    "Email node %s missing",
                    SALES_NODE_IDS["send_email"],
                )
                return

            email_payload = {
                "body": final_message,
                "subject": response.get("subject"),
                "human_notes": response.get("notes"),
            }

            events_to_emit.extend(
                await _enqueue_task_node(
                    session=session,
                    run=workflow_run,
                    node=email_node,
                    input_payload={
                        "lead": lead,
                        "human": response,
                    },
                    task_payload=email_payload,
                )
            )

    await _emit(events_to_emit)


async def _handle_task_completed(event: Dict[str, Any]) -> None:
    node_run_id = event.get("nodeRunId") or event.get("node_run_id")
    run_id = event.get("runId")
    payload = event.get("payload") or {}

    if not node_run_id or not run_id:
        logger.warning("task.completed missing identifiers")
        return

    events_to_emit: List[KafkaMessage] = []

    async with AsyncSessionLocal() as session:
        async with session.begin():
            node_run = await session.get(NodeRun, uuid.UUID(node_run_id))
            if not node_run:
                logger.warning("NodeRun %s not found", node_run_id)
                return

            workflow_run = await session.get(WorkflowRun, node_run.run_id)
            if not workflow_run:
                logger.warning("WorkflowRun %s not found", node_run.run_id)
                return

            node_run.output = payload
            node_run.status = "completed"
            session.add(node_run)

            state = workflow_run.current_state or {}
            _append_history(
                state,
                {
                    "event": settings.TASK_COMPLETED_TOPIC,
                    "node_id": str(node_run.node_id),
                    "output": payload,
                },
            )

            node_id_str = str(node_run.node_id)

            if node_id_str == str(SALES_NODE_IDS["send_email"]):
                state["email"] = {
                    "status": "completed",
                    "output": payload,
                }
                state["awaiting"] = settings.USER_BOOKED_EVENT_TOPIC
                workflow_run.status = "waiting"
                logger.info(
                    "Email completed for run %s, awaiting customer response",
                    workflow_run.id,
                )

            elif node_id_str == str(SALES_NODE_IDS["schedule_meeting"]):
                state["meeting"] = {
                    "status": "completed",
                    "details": payload,
                }
                workflow_run.status = "running"

                crm_node = await session.get(
                    Node, SALES_NODE_IDS["crm_update"]
                )
                if not crm_node:
                    logger.error("CRM node %s missing", SALES_NODE_IDS["crm_update"])
                    return

                events_to_emit.extend(
                    await _enqueue_task_node(
                        session=session,
                        run=workflow_run,
                        node=crm_node,
                        input_payload={
                            "meeting": payload,
                            "lead": state.get("lead"),
                        },
                        task_payload={
                            "meeting_details": payload,
                        },
                    )
                )

            elif node_id_str == str(SALES_NODE_IDS["crm_update"]):
                state["crm"] = {
                    "status": "completed",
                    "output": payload,
                }
                state["status"] = "completed"
                workflow_run.status = "completed"
                workflow_run.current_state = state

                events_to_emit.append(
                    (
                        settings.SALES_DISCOVERY_COMPLETED_TOPIC,
                        workflow_run.external_ref,
                        {
                            "type": settings.SALES_DISCOVERY_COMPLETED_TOPIC,
                            "runId": str(workflow_run.id),
                            "workflowId": str(workflow_run.workflow_id),
                            "lead_id": workflow_run.external_ref,
                            "payload": {
                                "lead": state.get("lead"),
                                "meeting": state.get("meeting"),
                                "crm": state.get("crm"),
                                "history": state.get("history"),
                            },
                        },
                    )
                )
                workflow_run.current_state = state
                logger.info(
                    "Sales discovery workflow %s completed for lead %s",
                    workflow_run.id,
                    workflow_run.external_ref,
                )
            else:
                workflow_run.status = workflow_run.status or "running"
                workflow_run.current_state = state
                logger.info(
                    "Completed task for node %s in run %s",
                    node_id_str,
                    workflow_run.id,
                )

            workflow_run.current_state = state

    await _emit(events_to_emit)


async def _handle_user_booked(event: Dict[str, Any]) -> None:
    payload = event.get("payload") or {}
    lead_id = payload.get("lead_id")

    if not lead_id:
        logger.warning("user.booked_meeting missing lead_id")
        return

    events_to_emit: List[KafkaMessage] = []

    async with AsyncSessionLocal() as session:
        async with session.begin():
            run_stmt = (
                select(WorkflowRun)
                .where(WorkflowRun.workflow_id == SALES_WORKFLOW_ID)
                .where(WorkflowRun.external_ref == lead_id)
                .order_by(WorkflowRun.created_at.desc())
            )
            result = await session.execute(run_stmt)
            workflow_run = result.scalars().first()
            if not workflow_run:
                logger.warning(
                    "No workflow run found for lead %s", lead_id
                )
                return

            if workflow_run.status not in {"running", "waiting"}:
                logger.info(
                    "Workflow run %s already %s; ignoring meeting event",
                    workflow_run.id,
                    workflow_run.status,
                )
                return

            state = workflow_run.current_state or {}
            state["awaiting"] = None
            state["customer_action"] = {
                "type": settings.USER_BOOKED_EVENT_TOPIC,
                "payload": payload,
            }
            workflow_run.current_state = state

            schedule_node = await session.get(
                Node, SALES_NODE_IDS["schedule_meeting"]
            )
            if not schedule_node:
                logger.error(
                    "Schedule meeting node %s missing",
                    SALES_NODE_IDS["schedule_meeting"],
                )
                return

            events_to_emit.extend(
                await _enqueue_task_node(
                    session=session,
                    run=workflow_run,
                    node=schedule_node,
                    input_payload={
                        "lead": state.get("lead"),
                        "booking_request": payload,
                    },
                    task_payload={
                        "preferred_slots": payload.get("preferred_slots"),
                        "lead_notes": payload.get("notes"),
                    },
                )
            )

    await _emit(events_to_emit)


async def _enqueue_agent_reasoning(
    session,
    run: WorkflowRun,
    node: Node,
    lead_payload: Dict[str, Any],
) -> List[KafkaMessage]:
    node_run = NodeRun(
        id=uuid.uuid4(),
        run_id=run.id,
        node_id=node.id,
        status="in_progress",
        input={"lead": lead_payload},
    )
    session.add(node_run)
    await session.flush()

    state = run.current_state or {}
    state["agent"] = {
        "status": "in_progress",
        "node_run_id": str(node_run.id),
    }
    run.current_state = state

    event_body = {
        "type": settings.AGENT_REQUEST_TOPIC,
        "runId": str(run.id),
        "nodeId": str(node.id),
        "nodeRunId": str(node_run.id),
        "lead_id": run.external_ref,
        "payload": {
            "lead": lead_payload,
            "history": state.get("history", []),
            "instructions": (node.config or {}).get("instructions"),
        },
    }

    return [
        (
            settings.AGENT_REQUEST_TOPIC,
            run.external_ref,
            event_body,
        )
    ]


async def _enqueue_human_review(
    session,
    run: WorkflowRun,
    node: Node,
    agent_output: Dict[str, Any],
) -> List[KafkaMessage]:
    node_run = NodeRun(
        id=uuid.uuid4(),
        run_id=run.id,
        node_id=node.id,
        status="waiting",
        input={"agent_output": agent_output},
    )
    session.add(node_run)
    await session.flush()

    task = HumanTask(
        id=uuid.uuid4(),
        run_id=run.id,
        node_run_id=node_run.id,
        prompt={
            "title": (node.config or {}).get(
                "title", "Review agent drafted email"
            ),
            "agent_output": agent_output,
            "options": (node.config or {}).get("options"),
        },
        status="pending",
    )
    session.add(task)

    state = run.current_state or {}
    state["human"] = {
        "status": "pending",
        "task_id": str(task.id),
        "node_run_id": str(node_run.id),
    }
    run.current_state = state

    event_body = {
        "type": settings.HUMAN_INPUT_REQUESTED_TOPIC,
        "runId": str(run.id),
        "nodeId": str(node.id),
        "nodeRunId": str(node_run.id),
        "taskId": str(task.id),
        "lead_id": run.external_ref,
        "payload": {
            "prompt": task.prompt,
            "lead": state.get("lead"),
            "agent_output": agent_output,
        },
    }

    return [
        (
            settings.HUMAN_INPUT_REQUESTED_TOPIC,
            run.external_ref,
            event_body,
        )
    ]


async def _enqueue_task_node(
    session,
    run: WorkflowRun,
    node: Node,
    input_payload: Dict[str, Any],
    task_payload: Optional[Dict[str, Any]] = None,
) -> List[KafkaMessage]:
    node_run = NodeRun(
        id=uuid.uuid4(),
        run_id=run.id,
        node_id=node.id,
        status="in_progress",
        input=input_payload,
    )
    session.add(node_run)
    await session.flush()

    state = run.current_state or {}
    run.current_state = state

    base_payload = dict((node.config or {}).get("payload") or {})
    if task_payload:
        base_payload.update(task_payload)

    base_payload["task_type"] = (
        base_payload.get("task_type")
        or (node.config or {}).get("task_type")
        or node.type
        or "task"
    )
    base_payload.setdefault(
        "context",
        {
            "lead": state.get("lead"),
            "history": state.get("history"),
        },
    )

    if email_to := base_payload.get("to_field"):
        lead = state.get("lead") or {}
        base_payload.setdefault("to", lead.get(email_to))

    event_body = {
        "type": settings.TASK_REQUEST_TOPIC,
        "runId": str(run.id),
        "nodeId": str(node.id),
        "nodeRunId": str(node_run.id),
        "lead_id": run.external_ref,
        "payload": base_payload,
    }

    return [
        (
            settings.TASK_REQUEST_TOPIC,
            run.external_ref,
            event_body,
        )
    ]


async def _handle_workflow_triggered(event: Dict[str, Any]) -> None:
    """Handle workflow.triggered events for general workflow execution"""
    payload = event.get("payload") or {}
    workflow_id = payload.get("workflow_id")
    input_data = payload.get("input") or {}
    
    if not workflow_id:
        logger.warning("workflow.triggered missing workflow_id, skipping")
        return
    
    events_to_emit: List[KafkaMessage] = []
    
    async with AsyncSessionLocal() as session:
        async with session.begin():
            # Get the workflow
            workflow = await session.get(Workflow, uuid.UUID(workflow_id))
            if not workflow:
                logger.error("Workflow %s not found", workflow_id)
                return
            
            # Create workflow run
            run = WorkflowRun(
                id=uuid.uuid4(),
                workflow_id=uuid.UUID(workflow_id),
                status="running",
                external_ref=f"run-{uuid.uuid4()}",
                current_state={
                    "status": "running",
                    "input": input_data,
                    "history": [
                        {
                            "event": "workflow.triggered",
                            "payload": payload,
                        }
                    ],
                },
            )
            session.add(run)
            await session.flush()
            
            # Find the first node (start node) - for simplicity, get the first node
            node_stmt = (
                select(Node)
                .where(Node.workflow_id == uuid.UUID(workflow_id))
                .order_by(Node.created_at)
                .limit(1)
            )
            result = await session.execute(node_stmt)
            start_node = result.scalars().first()
            
            if not start_node:
                logger.error("No nodes found for workflow %s", workflow_id)
                return
            
            # Create node run and emit task
            events_to_emit.extend(
                await _enqueue_task_node(
                    session=session,
                    run=run,
                    node=start_node,
                    input_payload={"workflow_input": input_data},
                    task_payload=input_data,
                )
            )
    
    await _emit(events_to_emit)
    logger.info("Workflow %s triggered and started", workflow_id)


def _append_history(state: Dict[str, Any], entry: Dict[str, Any]) -> None:
    history = state.get("history") or []
    history.append(entry)
    state["history"] = history


async def _emit(events: List[KafkaMessage]) -> None:
    for topic, key, value in events:
        await producer.emit(topic, key or "", value)
