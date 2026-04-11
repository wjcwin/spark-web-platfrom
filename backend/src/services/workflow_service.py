"""Workflow service for managing workflows."""

from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.workflow import Workflow
from src.lib.logging import get_logger

logger = get_logger(__name__)


class WorkflowService:
    """Service for managing workflows."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def create_workflow(
        self,
        name: str,
        tasks: dict[str, Any],
        description: str | None = None,
        failure_policy: str = Workflow.POLICY_STOP,
    ) -> Workflow:
        """Create a new workflow."""
        workflow = Workflow(
            name=name,
            description=description,
            tasks=tasks,
            failure_policy=failure_policy,
        )
        self.session.add(workflow)
        await self.session.commit()
        await self.session.refresh(workflow)
        logger.info(f"Created workflow: {workflow.id}")
        return workflow

    async def get_workflow(self, workflow_id: str) -> Workflow | None:
        """Get a workflow by ID."""
        result = await self.session.execute(
            select(Workflow).where(Workflow.id == workflow_id)
        )
        return result.scalar_one_or_none()

    async def list_workflows(self) -> list[Workflow]:
        """List all workflows."""
        result = await self.session.execute(
            select(Workflow).order_by(Workflow.created_at.desc())
        )
        return list(result.scalars().all())

    async def update_workflow(
        self,
        workflow_id: str,
        **updates: Any,
    ) -> Workflow | None:
        """Update a workflow."""
        workflow = await self.get_workflow(workflow_id)
        if not workflow:
            return None

        for key, value in updates.items():
            if hasattr(workflow, key) and value is not None:
                setattr(workflow, key, value)

        workflow.updated_at = datetime.utcnow()
        await self.session.commit()
        await self.session.refresh(workflow)
        return workflow

    async def delete_workflow(self, workflow_id: str) -> bool:
        """Delete a workflow."""
        workflow = await self.get_workflow(workflow_id)
        if not workflow:
            return False

        await self.session.delete(workflow)
        await self.session.commit()
        return True

    def validate_workflow_tasks(self, tasks: dict[str, Any]) -> tuple[bool, str]:
        """Validate workflow tasks structure.

        Returns:
            Tuple of (is_valid, error_message)
        """
        nodes = tasks.get("nodes", [])
        edges = tasks.get("edges", [])

        if not nodes:
            return False, "Workflow must have at least one task"

        # Check for cycles using DFS
        node_ids = {n.get("id") for n in nodes if n.get("id")}

        # Build adjacency list
        adj: dict[str, list[str]] = {nid: [] for nid in node_ids}
        for edge in edges:
            source = edge.get("source")
            target = edge.get("target")
            if source in node_ids and target in node_ids:
                adj[source].append(target)

        # Detect cycles
        visited = set()
        rec_stack = set()

        def has_cycle(node: str) -> bool:
            visited.add(node)
            rec_stack.add(node)

            for neighbor in adj[node]:
                if neighbor not in visited:
                    if has_cycle(neighbor):
                        return True
                elif neighbor in rec_stack:
                    return True

            rec_stack.remove(node)
            return False

        for node_id in node_ids:
            if node_id not in visited:
                if has_cycle(node_id):
                    return False, "Workflow contains cycles"

        return True, ""

    def get_execution_order(self, tasks: dict[str, Any]) -> list[str]:
        """Get task execution order using topological sort."""
        nodes = tasks.get("nodes", [])
        edges = tasks.get("edges", [])

        node_ids = [n.get("id") for n in nodes if n.get("id")]

        # Build in-degree map
        in_degree: dict[str, int] = {nid: 0 for nid in node_ids}
        adj: dict[str, list[str]] = {nid: [] for nid in node_ids}

        for edge in edges:
            source = edge.get("source")
            target = edge.get("target")
            if source in in_degree and target in in_degree:
                adj[source].append(target)
                in_degree[target] += 1

        # Topological sort using Kahn's algorithm
        queue = [nid for nid in node_ids if in_degree[nid] == 0]
        result = []

        while queue:
            current = queue.pop(0)
            result.append(current)

            for neighbor in adj[current]:
                in_degree[neighbor] -= 1
                if in_degree[neighbor] == 0:
                    queue.append(neighbor)

        return result