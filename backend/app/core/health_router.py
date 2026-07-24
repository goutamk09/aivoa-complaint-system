from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ExternalServiceError
from app.shared.db.session import check_database_connection, get_db_session

router = APIRouter(tags=["health"])


@router.get("/health")
async def liveness() -> dict[str, str]:
    """Is the process up at all? No dependencies checked."""
    return {"status": "ok"}


@router.get("/health/db")
async def readiness(session: AsyncSession = Depends(get_db_session)) -> dict[str, str]:
    """Is the process ready to serve real traffic, i.e. can it reach Postgres?"""
    reachable = await check_database_connection(session)
    if not reachable:
        raise ExternalServiceError("Database is not reachable")
    return {"status": "ok", "database": "reachable"}
