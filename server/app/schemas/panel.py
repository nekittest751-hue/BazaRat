import uuid

from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    username: str
    password: str


class TokenPair(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int


class PanelUserOut(BaseModel):
    id: uuid.UUID
    username: str
    role: str


class PanelMessage(BaseModel):
    type: str
    payload: dict
