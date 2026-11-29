# FastAPI entry point; run with `uv run uvicorn app.main:app --reload`, docs at /docs.

from typing import Annotated, Literal

from fastapi import Depends, FastAPI
from pydantic import BaseModel

from app.config import Settings, get_settings

app = FastAPI(title="Enterprise AI Assistant", version="0.1.0")

# Endpoints typed with SettingsDep get settings injected (and tests can override them).
SettingsDep = Annotated[Settings, Depends(get_settings)]


# Response schema: FastAPI validates the return value and documents it in /docs.
class HealthResponse(BaseModel):
    status: Literal["ok"]
    env: str
    version: str


# Liveness check for Docker's HEALTHCHECK; async because it does no blocking I/O.
@app.get("/health", tags=["ops"])
async def health(settings: SettingsDep) -> HealthResponse:
    return HealthResponse(status="ok", env=settings.app_env, version=app.version)
