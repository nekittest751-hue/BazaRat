import uuid
from typing import Annotated

from fastapi import Depends, Header, HTTPException, Query, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import TokenError, decode_token
from app.db.models import Agent, PanelRole, PanelUser
from app.db.session import get_session

bearer = HTTPBearer(auto_error=False)

DbSession = Annotated[AsyncSession, Depends(get_session)]


async def current_agent(
    session: DbSession,
    authorization: Annotated[str | None, Header()] = None,
    x_agent_token: Annotated[str | None, Header(alias="X-Agent-Token")] = None,
    token: Annotated[str | None, Query()] = None,
) -> Agent:
    raw = x_agent_token or token
    if not raw and authorization and authorization.lower().startswith("bearer "):
        raw = authorization[7:]
    if not raw:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "missing agent token")
    try:
        payload = decode_token(raw, "agent")
        agent_id = uuid.UUID(payload["sub"])
    except (TokenError, KeyError, ValueError):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "invalid agent token") from None

    agent = await session.get(Agent, agent_id)
    if agent is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "unknown agent")
    return agent


async def current_panel_user(
    session: DbSession,
    creds: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> PanelUser:
    if creds is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "missing credentials")
    try:
        payload = decode_token(creds.credentials, "panel")
        user_id = uuid.UUID(payload["sub"])
    except (TokenError, KeyError, ValueError):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "invalid token") from None

    user = await session.get(PanelUser, user_id)
    if user is None or not user.is_active:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "inactive user")
    return user


def require_role(*roles: PanelRole):
    async def _guard(user: Annotated[PanelUser, Depends(current_panel_user)]) -> PanelUser:
        if roles and user.role not in roles:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "insufficient role")
        return user

    return _guard


CurrentAgent = Annotated[Agent, Depends(current_agent)]
CurrentUser = Annotated[PanelUser, Depends(current_panel_user)]
Operator = Annotated[PanelUser, Depends(require_role(PanelRole.ADMIN, PanelRole.OPERATOR))]
