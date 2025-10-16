# FILE: services/orchestrator/src/core/router.py
from sqlalchemy import and_, select

from src.state.models import Node, NodeConnection


async def get_start_nodes(workflow_id, session):
    """Return nodes that have no incoming edges within the workflow DAG."""
    stmt = (
        select(Node)
        .outerjoin(
            NodeConnection,
            and_(
                NodeConnection.workflow_id == workflow_id,
                NodeConnection.to_node == Node.id,
            ),
        )
        .where(Node.workflow_id == workflow_id)
        .where(NodeConnection.id.is_(None))
    )
    result = await session.execute(stmt)
    nodes = result.scalars().all()
    if nodes:
        return nodes

    # Fallback to any nodes explicitly marked as start via config/type
    stmt = (
        select(Node)
        .where(Node.workflow_id == workflow_id)
        .where(Node.type == "start")
    )
    result = await session.execute(stmt)
    nodes = result.scalars().all()
    if nodes:
        return nodes

    # As a final fallback (misconfigured DAG), return all nodes
    result = await session.execute(select(Node).where(Node.workflow_id == workflow_id))
    return result.scalars().all()


async def get_next_nodes(workflow_id, node_id, session):
    """Return downstream nodes reachable from the given node in the workflow DAG."""
    stmt = (
        select(Node)
        .join(
            NodeConnection,
            and_(
                NodeConnection.workflow_id == workflow_id,
                NodeConnection.to_node == Node.id,
            ),
        )
        .where(NodeConnection.from_node == node_id)
    )
    res = await session.execute(stmt)
    return res.scalars().all()
