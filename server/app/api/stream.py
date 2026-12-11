from __future__ import annotations

import asyncio
import json
import uuid
from collections.abc import AsyncIterator
from datetime import UTC, datetime

from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse
from sqlalchemy import select

from app.config import settings
from app.core.deps import CurrentAgent, DbSession
from app.core.hub import hub
from app.db.models import AgentStatus, Task, TaskStatus

router = APIRouter()

SSE_HEADERS = {
    "Cache-Control": "no-cache, no-transform",
    "Connection": "keep-alive",
    "X-Accel-Buffering": "no",
    "Content-Type": "text/event-stream; charset=utf-8",
}


def _frame(event: str, data: dict, event_id: int | None = None) -> str:
    parts = []
    if event_id is not None:
        parts.append(f"id: {event_id}")
    parts.append(f"event: {event}")
    parts.append("data: " + json.dumps(data, separators=(",", ":"), ensure_ascii=False))
    return "\n".join(parts) + "\n\n"


async def _resend_missed(session, agent_id: uuid.UUID, last_id: int) -> list[str]:
    rows = (
        await session.scalars(
            select(Task)
            .where(
                Task.agent_id == agent_id,
                Task.status.in_([TaskStatus.SENT, TaskStatus.PENDING]),
                Task.seq > last_id,
            )
            .order_by(Task.seq)
            .limit(200)
        )
    ).all()
    frames = []
    for task in rows:
        task.status = TaskStatus.SENT
        task.sent_at = task.sent_at or datetime.now(UTC)
        frames.append(_frame("task", {"id": str(task.id), "seq": task.seq, "command": task.command}, task.seq))
    return frames


async def _event_source(request: Request, session, agent) -> AsyncIterator[str]:
    agent_id = agent.id
    last_id = 0
    raw_last = request.headers.get("last-event-id")
    if raw_last and raw_last.isdigit():
        last_id = int(raw_last)

    queue = await hub.agent_queue(agent_id)
    agent.status = AgentStatus.ONLINE
    agent.connected_at = datetime.now(UTC)
    agent.last_seen = datetime.now(UTC)
    await session.commit()

    yield _frame("hello", {"agent_id": str(agent_id), "server_time": datetime.now(UTC).isoformat(), "ping": settings.sse_ping_interval})
    if last_id:
        for frame in await _resend_missed(session, agent_id, last_id):
            yield frame
        await session.commit()

    await hub.mark_online(agent_id)
    try:
        while True:
            if await request.is_disconnected():
                break
            try:
                event = await asyncio.wait_for(queue.get(), timeout=settings.sse_ping_interval)
            except asyncio.TimeoutError:
                yield _frame("ping", {"t": int(datetime.now(UTC).timestamp())})
                continue

            kind = event.get("event", "task")
            if kind == "task":
                yield _frame("task", event["data"], event.get("seq"))
            elif kind == "drain":
                yield _frame("drain", {})
            elif kind == "config":
                yield _frame("config", event.get("data", {}))
            else:
                yield _frame(kind, event.get("data", {}))
    finally:
        agent.status = AgentStatus.OFFLINE
        agent.last_seen = datetime.now(UTC)
        await session.commit()
        await hub.mark_offline(agent_id)


@router.get("/stream/{agent_id}")
async def stream(agent_id: uuid.UUID, request: Request, agent: CurrentAgent, session: DbSession):
    if agent.id != agent_id:
        agent_id = agent.id
    return StreamingResponse(
        _event_source(request, session, agent),
        media_type="text/event-stream",
        headers=SSE_HEADERS,
    )
