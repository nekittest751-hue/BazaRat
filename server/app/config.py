from functools import lru_cache
from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    database_url: str = Field(alias="DATABASE_URL")
    secret_key: str = Field(alias="SECRET_KEY", min_length=32)

    agent_token_ttl_days: int = Field(default=3650, alias="AGENT_TOKEN_TTL_DAYS")
    panel_token_ttl_minutes: int = Field(default=720, alias="PANEL_TOKEN_TTL_MINUTES")

    public_base_url: str = Field(default="http://127.0.0.1:8000", alias="PUBLIC_BASE_URL")
    storage_dir: Path = Field(default=Path("/data/storage"), alias="STORAGE_DIR")
    build_dir: Path = Field(default=Path("/data/builds"), alias="BUILD_DIR")
    
    # ИСПРАВЛЕННАЯ ПЕРЕМЕННАЯ ЗДЕСЬ:
    agent_source_dir: Path = Field(default=Path("/app/agent_src"), alias="AGENT_SOURCE_DIR")

    admin_username: str = Field(default="admin", alias="ADMIN_USERNAME")
    admin_password: str = Field(default="admin", alias="ADMIN_PASSWORD")

    chunk_size: int = Field(default=262_144, alias="CHUNK_SIZE")
    max_upload_bytes: int = Field(default=512 * 1024 * 1024, alias="MAX_UPLOAD_BYTES")

    heartbeat_timeout: int = Field(default=90, alias="HEARTBEAT_TIMEOUT")
    sse_ping_interval: int = 15

    cors_origins: list[str] = ["*"]

    @field_validator("database_url")
    @classmethod
    def _force_async_driver(cls, v: str) -> str:
        if v.startswith("postgresql://"):
            return v.replace("postgresql://", "postgresql+asyncpg://", 1)
        return v

    def ensure_dirs(self) -> None:
        for p in (self.storage_dir, self.build_dir):
            p.mkdir(parents=True, exist_ok=True)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    s = Settings()
    s.ensure_dirs()
    return s


settings = get_settings()
