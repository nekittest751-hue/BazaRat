import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.db.models import AgentStatus


class AgentRegister(BaseModel):
    hwid: str = Field(min_length=8, max_length=128)
    hostname: str = Field(default="", max_length=255)
    username: str = Field(default="", max_length=128)
    os: str = Field(default="", max_length=128)
    os_version: str = Field(default="", max_length=255)
    arch: str = Field(default="", max_length=32)
    privileges: str = Field(default="user", max_length=32)
    agent_version: str = Field(default="", max_length=32)


class AgentRegistered(BaseModel):
    agent_id: uuid.UUID
    token: str
    poll_interval: int = 15
    heartbeat_interval: int = 30


class Heartbeat(BaseModel):
    load: float | None = None
    ram_free_mb: int | None = None


class AgentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    hwid: str
    hostname: str
    username: str
    os: str
    os_version: str
    arch: str
    ip: str
    country: str
    privileges: str
    status: AgentStatus
    last_seen: datetime
    connected_at: datetime | None
    agent_version: str
    tags: list[str]
    note: str
    pinned: bool
    created_at: datetime


class AgentPatch(BaseModel):
    note: str | None = Field(default=None, max_length=4096)
    tags: list[str] | None = None
    pinned: bool | None = None
