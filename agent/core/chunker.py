from __future__ import annotations

import base64
from collections.abc import AsyncIterator
from pathlib import Path

CHUNK = 256 * 1024


async def iter_file_chunks(path: Path, chunk: int = CHUNK) -> AsyncIterator[bytes]:
    with path.open("rb") as fh:
        while block := fh.read(chunk):
            yield block


def encode(block: bytes) -> str:
    return base64.b64encode(block).decode("ascii")
