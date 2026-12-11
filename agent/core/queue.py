from __future__ import annotations

import asyncio
from collections import deque
from typing import Any


class OfflineQueue:
    """Результаты, не доставленные из-за обрыва. Переживает реконнект, но не рестарт."""

    def __init__(self, maxlen: int = 100) -> None:
        self._items: deque[dict[str, Any]] = deque(maxlen=maxlen)
        self._lock = asyncio.Lock()
        self._event = asyncio.Event()

    async def put(self, item: dict[str, Any]) -> None:
        async with self._lock:
            self._items.append(item)
        self._event.set()

    async def take_all(self) -> list[dict[str, Any]]:
        async with self._lock:
            items = list(self._items)
            self._items.clear()
            if not items:
                self._event.clear()
        return items

    async def wait(self, timeout: float) -> bool:
        try:
            await asyncio.wait_for(self._event.wait(), timeout)
            return True
        except asyncio.TimeoutError:
            return False

    def __len__(self) -> int:
        return len(self._items)
