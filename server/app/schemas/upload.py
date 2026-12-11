import uuid

from pydantic import BaseModel, Field


class UploadInit(BaseModel):
    remote_path: str
    size: int = Field(ge=0)
    direction: str = Field(default="down", pattern="^(up|down)$")
    sha256: str = Field(default="", max_length=64)


class UploadInitOut(BaseModel):
    upload_id: str
    chunk_size: int


class UploadChunk(BaseModel):
    upload_id: str
    index: int = Field(ge=0)
    data: str  # base64


class UploadFinish(BaseModel):
    upload_id: str
    sha256: str = Field(default="", max_length=64)
