import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.db.models import StolenType


class StolenIn(BaseModel):
    type: StolenType
    domain: str | None = None
    data: dict


class StolenBatch(BaseModel):
    items: list[StolenIn]


class StolenOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    agent_id: uuid.UUID
    type: StolenType
    domain: str | None
    data: dict
    created_at: datetime
