import hashlib
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any, Literal

from jose import JWTError, jwt
from passlib.context import CryptContext

from app.config import settings

ALGORITHM = "HS256"
TokenKind = Literal["agent", "panel"]

pwd = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(raw: str) -> str:
    return pwd.hash(raw)


def verify_password(raw: str, hashed: str) -> bool:
    return pwd.verify(raw, hashed)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _encode(subject: str, kind: TokenKind, ttl: timedelta, **extra: Any) -> str:
    now = datetime.now(UTC)
    payload: dict[str, Any] = {
        "sub": subject,
        "typ": kind,
        "iat": int(now.timestamp()),
        "exp": int((now + ttl).timestamp()),
        "jti": uuid.uuid4().hex,
        **extra,
    }
    return jwt.encode(payload, settings.secret_key, algorithm=ALGORITHM)


def create_agent_token(agent_id: uuid.UUID, hwid: str) -> str:
    return _encode(str(agent_id), "agent", timedelta(days=settings.agent_token_ttl_days), hwid=hwid)


def create_panel_token(user_id: uuid.UUID, role: str) -> str:
    return _encode(
        str(user_id), "panel", timedelta(minutes=settings.panel_token_ttl_minutes), role=role
    )


class TokenError(Exception):
    pass


def decode_token(token: str, kind: TokenKind) -> dict[str, Any]:
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=[ALGORITHM])
    except JWTError as exc:
        raise TokenError(str(exc)) from exc
    if payload.get("typ") != kind:
        raise TokenError(f"expected token kind {kind!r}")
    return payload
