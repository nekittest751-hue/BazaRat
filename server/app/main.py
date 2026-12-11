from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select, update

from app.api import agent as agent_api
from app.api import build as build_api
from app.api import panel as panel_api
from app.api import stream as stream_api
from app.config import settings
from app.core.security import hash_password
from app.db.models import Agent, AgentStatus, PanelRole, PanelUser
from app.db.session import SessionLocal, engine


async def _bootstrap_admin() -> None:
    async with SessionLocal() as session:
        exists = await session.scalar(
            select(PanelUser.id).where(PanelUser.username == settings.admin_username)
        )
        if exists is None:
            session.add(
                PanelUser(
                    username=settings.admin_username,
                    password_hash=hash_password(settings.admin_password),
                    role=PanelRole.ADMIN,
                )
            )
            await session.commit()


async def _reset_online_flags() -> None:
    async with SessionLocal() as session:
        await session.execute(update(Agent).values(status=AgentStatus.OFFLINE))
        await session.commit()


@asynccontextmanager
async def lifespan(app: FastAPI):
    await _bootstrap_admin()
    await _reset_online_flags()
    yield
    await engine.dispose()


app = FastAPI(
    title="BazaRat Next Gen",
    version="1.0.0",
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(agent_api.router, prefix="/api", tags=["agent"])
app.include_router(stream_api.router, prefix="/api", tags=["stream"])
app.include_router(panel_api.router, prefix="/api", tags=["panel"])
app.include_router(build_api.router, prefix="/api", tags=["build"])


@app.get("/api/health", tags=["meta"])
async def health() -> dict[str, str]:
    return {"status": "ok", "version": app.version}
