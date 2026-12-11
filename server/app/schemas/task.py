import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.db.models import TaskStatus

CommandName = Literal[
    "shell", "screen", "sysinfo", "files_list", "files_download",
    "files_upload", "files_delete", "stealer_run", "processes", "kill",
    "elevate", "uninstall", "update", "sleep",
]


class Command(BaseModel):
    cmd: CommandName
    args: dict[str, Any] = Field(default_factory=dict)


class TaskCreate(BaseModel):
    agent_id: uuid.UUID
    command: Command
    priority: int = Field(default=0, ge=0, le=10)


class TaskOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    seq: int
    agent_id: uuid.UUID
    command: dict
    status: TaskStatus
    result: dict | None
    error: str | None
    exit_code: int | None
    duration_ms: int | None
    created_at: datetime
    sent_at: datetime | None
    finished_at: datetime | None


class TaskResult(BaseModel):
    task_id: uuid.UUID
    status: Literal["done", "error"]
    result: dict | None = None
    error: str | None = None
    exit_code: int | None = None
    duration_ms: int | None = None

    @model_validator(mode="after")
    def _check(self) -> "TaskResult":
        if self.status == "error" and not self.error:
            self.error = "unspecified error"
        return self


class StreamEvent(BaseModel):
    event: Literal["task", "ping", "config", "drain"]
    data: dict
