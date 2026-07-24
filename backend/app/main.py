import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.complaints.router import router as complaints_router
from app.core.config import get_settings
from app.core.exceptions import register_exception_handlers
from app.core.health_router import router as health_router
from app.core.logging import configure_logging
from app.drafts.router import router as drafts_router

settings = get_settings()
configure_logging(settings.environment)
logger = logging.getLogger("app")


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting up (environment=%s)", settings.environment)
    yield
    logger.info("Shutting down")


app = FastAPI(title="AIVOA Complaint Management API", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

register_exception_handlers(app)

app.include_router(health_router)
app.include_router(complaints_router)
app.include_router(drafts_router)
