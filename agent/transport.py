from __future__ import annotations

import asyncio
import json
import random
from collections.abc import Awaitable, Callable

import httpx
from tenacity import AsyncRetrying, retry_if_exception_type, wait_exponential_jitter

from config import Config
from core.queue import OfflineQueue

Handler = Callable[[dict], Awaitable[dict]]


class Transport:
    def __init__(self, cfg: Config, queue: OfflineQueue) -> None:
        self.cfg = cfg
        self.queue = queue
        self.token: str | None = cfg.load_token()
        self.agent_id: str | None = cfg.load_agent_id()
        self.client = httpx.AsyncClient(
            base_url=cfg.api,
            timeout=httpx.Timeout(30.0, read=None),
            headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36"},
            follow_redirects=True,
            limits=httpx.Limits(max_connections=8, max_keepalive_connections=4),
        )
        self._stop = asyncio.Event()

    # ---------- auth ----------

    def _auth(self) -> dict[str, str]:
        return {"X-Agent-Token": self.token} if self.token else {}

    async def register(self, info: dict) -> None:
        if self.cfg.register_token:
            info = {**info, "register_token": self.cfg.register_token}
        resp = await self.client.post("/register", json=info)
        resp.raise_for_status()
        payload = resp.json()
        self.agent_id = payload["agent_id"]
        self.token = payload["token"]
        self.cfg.save_agent_id(self.agent_id)
        self.cfg.save_token(self.token)

    async def ensure_registered(self, info_factory: Callable[[], dict]) -> None:
        if self.token and self.agent_id:
            probe = await self.client.post("/heartbeat", json={}, headers=self._auth())
            if probe.status_code == 204:
                return
        await self.register(info_factory())

    # ---------- outgoing ----------

    async def post_result(self, task_id: str, payload: dict) -> None:
        body = {"task_id": task_id, **payload}
        try:
            resp = await self.client.post("/result", json=body, headers=self._auth())
            if resp.status_code == 401:
                await self.queue.put(body)
                raise httpx.HTTPStatusError("unauthorized", request=resp.request, response=resp)
            resp.raise_for_status()
        except (httpx.TransportError, httpx.HTTPStatusError):
            await self.queue.put(body)

    async def post_output(self, task_id: str, chunk: str) -> None:
        try:
            await self.client.post("/output", json={"task_id": task_id, "chunk": chunk}, headers=self._auth())
        except httpx.TransportError:
            pass

    async def flush_queue(self) -> None:
        for body in await self.queue.take_all():
            try:
                await self.client.post("/result", json=body, headers=self._auth())
            except httpx.TransportError:
                await self.queue.put(body)

    async def heartbeat_loop(self, metrics_factory: Callable[[], dict]) -> None:
        while not self._stop.is_set():
            try:
                await self.client.post("/heartbeat", json=metrics_factory(), headers=self._auth())
            except httpx.TransportError:
                pass
            await asyncio.sleep(self.cfg.heartbeat + random.randint(0, max(self.cfg.jitter, 1)))

    # ---------- SSE ----------

    async def stream(self, dispatch: Callable[[dict], Awaitable[None]]) -> None:
        headers = {**self._auth(), "Accept": "text/event-stream", "Cache-Control": "no-cache"}
        async with self.client.stream("GET", f"/stream/{self.agent_id}", headers=headers) as resp:
            resp.raise_for_status()
            event, data_lines = "message", []
            async for raw in resp.aiter_lines():
                line = raw.rstrip("\r")
                if not line:
                    if data_lines:
                        try:
                            payload = json.loads("".join(data_lines))
                        except json.JSONDecodeError:
                            payload = {}
                        if event == "task":
                            await dispatch(payload)
                        data_lines = []
                    event = "message"
                    continue
                if line.startswith(":"):
                    continue
                if line.startswith("event:"):
                    event = line[6:].strip()
                elif line.startswith("data:"):
                    data_lines.append(line[5:].lstrip())

    async def run_forever(self, dispatch: Callable[[dict], Awaitable[None]]) -> None:
        async for attempt in AsyncRetrying(
            retry=retry_if_exception_type((httpx.TransportError, httpx.HTTPStatusError, OSError)),
            wait=wait_exponential_jitter(initial=2, max=90, jitter=8),
            reraise=False,
        ):
            with attempt:
                await self.flush_queue()
                await self.stream(dispatch)

    def stop(self) -> None:
        self._stop.set()

    async def close(self) -> None:
        await self.client.aclose()
