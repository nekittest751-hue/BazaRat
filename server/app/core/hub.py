from __future__ import annotations

import asyncio
import contextlib
import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from fastapi import WebSocket

QUEUE_MAXSIZE = 1024
PANEL_QUEUE_MAXSIZE = 512


@dataclass(slots=True)
class PanelLink:
    id: uuid.UUID
    user_id: uuid.UUID
    role: str
    ws: WebSocket
    queue: asyncio.Queue[dict] = field(
        default_factory=lambda: asyncio.Queue(maxsize=PANEL_QUEUE_MAXSIZE)
    )
    subscriptions: set[uuid.UUID] = field(default_factory=set)

    def wants(self, agent_id: uuid.UUID | None) -> bool:
        return agent_id is None or not self.subscriptions or agent_id in self.subscriptions


class Hub:
    """In-process broker: agent command queues + panel fan-out."""

    def __init__(self) -> None:
        self._queues: dict[uuid.UUID, asyncio.Queue[dict]] = {}
        self._panels: dict[uuid.UUID, PanelLink] = {}
        self._online: set[uuid.UUID] = set()
        self._lock = asyncio.Lock()

    # ---------- agents ----------

    async def agent_queue(self, agent_id: uuid.UUID) -> asyncio.Queue[dict]:
        async with self._lock:
            q = self._queues.get(agent_id)
            if q is None:
                q = asyncio.Queue(maxsize=QUEUE_MAXSIZE)
                self._queues[agent_id] = q
            return q

    async def mark_online(self, agent_id: uuid.UUID) -> None:
        async with self._lock:
            self._online.add(agent_id)
        await self.publish("agent_online", {"agent_id": str(agent_id)})

    async def mark_offline(self, agent_id: uuid.UUID) -> None:
        async with self._lock:
            self._online.discard(agent_id)
        await self.publish("agent_offline", {"agent_id": str(agent_id)})

    def is_online(self, agent_id: uuid.UUID) -> bool:
        return agent_id in self._online

    async def dispatch(self, agent_id: uuid.UUID, event: dict) -> bool:
        q = await self.agent_queue(agent_id)
        try:
            q.put_nowait(event)
            return True
        except asyncio.QueueFull:
            return False

    async def pending_count(self, agent_id: uuid.UUID) -> int:
        q = self._queues.get(agent_id)
        return q.qsize() if q else 0

    async def drain_queue(self, agent_id: uuid.UUID) -> None:
        q = self._queues.get(agent_id)
        if q is None:
            return
        while not q.empty():
            with contextlib.suppress(asyncio.QueueEmpty):
                q.get_nowait()
            q.task_done()

    # ---------- panels ----------

    async def add_panel(self, user_id: uuid.UUID, role: str, ws: WebSocket) -> PanelLink:
        link = PanelLink(id=uuid.uuid4(), user_id=user_id, role=role, ws=ws)
        async with self._lock:
            self._panels[link.id] = link
        return link

    async def remove_panel(self, link_id: uuid.UUID) -> None:
        async with self._lock:
            self._panels.pop(link_id, None)

    async def publish(self, event: str, payload: dict, agent_id: uuid.UUID | None = None) -> None:
        message = {
            "type": event,
            "payload": payload,
            "ts": datetime.now(UTC).isoformat(),
        }
        for link in list(self._panels.values()):
            if not link.wants(agent_id):
                continue
            try:
                link.queue.put_nowait(message)
            except asyncio.QueueFull:
                with contextlib.suppress(asyncio.QueueEmpty):
                    link.queue.get_nowait()
                with contextlib.suppress(asyncio.QueueFull):
                    link.queue.put_nowait(message)

    async def stats(self) -> dict[str, Any]:
        return {
            "agents_online": len(self._online),
            "queued_commands": sum(q.qsize() for q in self._queues.values()),
            "panels": len(self._panels),
        }


hub = Hub()
