from __future__ import annotations

import hashlib
import secrets
import shutil
import uuid
from pathlib import Path

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.db.models import StoredFile
from app.schemas.upload import UploadInit

UPLOAD_ROOT = settings.storage_dir / "uploads"
UPLOAD_ROOT.mkdir(parents=True, exist_ok=True)


def _safe_name(remote_path: str) -> str:
    base = remote_path.replace("\\", "/").rstrip("/").rsplit("/", 1)[-1] or "file"
    return "".join(c for c in base if c.isalnum() or c in "._- ")[:180] or "file"


async def init_upload(session: AsyncSession, agent_id: uuid.UUID, payload: UploadInit) -> tuple[StoredFile, int]:
    if payload.size > settings.max_upload_bytes:
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, "file too large")

    upload_id = secrets.token_urlsafe(24)
    target_dir = settings.storage_dir / str(agent_id)
    target_dir.mkdir(parents=True, exist_ok=True)
    local_path = target_dir / f"{upload_id}__{_safe_name(payload.remote_path)}"
    local_path.touch()

    record = StoredFile(
        agent_id=agent_id,
        upload_id=upload_id,
        remote_path=payload.remote_path,
        local_path=str(local_path),
        size=0,
        sha256=payload.sha256,
        direction=payload.direction,
        complete=False,
    )
    session.add(record)
    await session.flush()
    return record, settings.chunk_size


async def _get_pending(session: AsyncSession, agent_id: uuid.UUID, upload_id: str) -> StoredFile:
    record = await session.scalar(
        select(StoredFile).where(StoredFile.upload_id == upload_id, StoredFile.agent_id == agent_id)
    )
    if record is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "unknown upload")
    if record.complete:
        raise HTTPException(status.HTTP_409_CONFLICT, "upload already finalized")
    return record


async def write_chunk(session: AsyncSession, agent_id: uuid.UUID, upload_id: str, index: int, data: bytes) -> None:
    record = await _get_pending(session, agent_id, upload_id)
    path = Path(record.local_path)

    current = path.stat().st_size
    if current % settings.chunk_size != 0:
        raise HTTPException(status.HTTP_409_CONFLICT, "previous chunk incomplete")
    expected = current // settings.chunk_size
    if index != expected:
        raise HTTPException(status.HTTP_409_CONFLICT, f"expected chunk {expected}, got {index}")

    if current + len(data) > settings.max_upload_bytes:
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, "upload exceeds limit")

    with path.open("ab") as fh:
        fh.write(data)
    record.size = current + len(data)


async def finalize_upload(session: AsyncSession, agent_id: uuid.UUID, upload_id: str, sha256: str) -> StoredFile:
    record = await _get_pending(session, agent_id, upload_id)
    path = Path(record.local_path)

    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1024 * 1024), b""):
            digest.update(block)
    actual = digest.hexdigest()

    if sha256 and sha256.lower() != actual:
        path.unlink(missing_ok=True)
        await session.delete(record)
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "checksum mismatch")

    record.sha256 = actual
    record.size = path.stat().st_size
    record.complete = True
    await session.flush()
    return record


async def get_file(session: AsyncSession, agent_id: uuid.UUID, file_id: uuid.UUID) -> StoredFile:
    record = await session.get(StoredFile, file_id)
    if record is None or record.agent_id != agent_id or not record.complete:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "file not found")
    if not Path(record.local_path).exists():
        raise HTTPException(status.HTTP_410_GONE, "file evicted from disk")
    return record


def purge_upload(record: StoredFile) -> None:
    shutil.rmtree(Path(record.local_path).parent, ignore_errors=True)
