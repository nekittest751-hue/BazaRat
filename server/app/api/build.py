from __future__ import annotations

import uuid
from pathlib import Path

from fastapi import APIRouter, HTTPException, status
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field, HttpUrl
from sqlalchemy import select

from app.core.deps import CurrentUser, DbSession, Operator
from app.db.models import BuildJob, BuildStatus
from app.services import builder

router = APIRouter()


class BuildRequest(BaseModel):
    server_url: HttpUrl
    name: str = Field(default="BazaRat", max_length=64)
    register_token: str = Field(default="", max_length=256)
    heartbeat: int = Field(default=30, ge=10, le=300)
    jitter: int = Field(default=20, ge=0, le=100)
    fake_error: bool = True
    persistence: bool = False
    startup_delay: int = Field(default=0, ge=0, le=600)
    mutex: str | None = Field(default=None, max_length=64)
    screen_quality: int = Field(default=65, ge=10, le=95)
    steal_paths: list[str] = Field(default_factory=list)


@router.post("/build", status_code=status.HTTP_202_ACCEPTED)
async def create_build(payload: BuildRequest, session: DbSession, user: Operator) -> dict:
    job = BuildJob(config=payload.model_dump(mode="json"), created_by=user.id)
    session.add(job)
    await session.flush()
    builder.spawn(job.id)
    return {"job_id": str(job.id)}


@router.get("/build/{job_id}")
async def get_build(job_id: uuid.UUID, session: DbSession, _: CurrentUser) -> dict:
    job = await session.get(BuildJob, job_id)
    if job is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "job not found")
    return {
        "id": str(job.id),
        "status": job.status.value,
        "progress": job.progress,
        "log": job.log,
        "artifact_name": job.artifact_name,
        "size": job.size,
    }


@router.get("/build/{job_id}/download")
async def download_build(job_id: uuid.UUID, session: DbSession, _: CurrentUser):
    job = await session.get(BuildJob, job_id)
    if job is None or job.status != BuildStatus.SUCCESS or not job.artifact_path:
        raise HTTPException(status.HTTP_409_CONFLICT, "artifact not ready")
    path = Path(job.artifact_path)
    if not path.exists():
        raise HTTPException(status.HTTP_410_GONE, "artifact evicted")
    return FileResponse(path, filename=job.artifact_name or path.name)


@router.delete("/build/{job_id}", status_code=status.HTTP_204_NO_CONTENT)
async def drop_build(job_id: uuid.UUID, session: DbSession, _: Operator) -> None:
    job = await session.get(BuildJob, job_id)
    if job is None:
        return
    if job.artifact_path:
        Path(job.artifact_path).unlink(missing_ok=True)
    await session.delete(job)
