"""
LifeSphere AI — FastAPI Application Entry Point
Multi-Agent Personal Decision Engine powered by Gemini
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import logging

from app.core.config import settings
from app.routes import analyze, history, health

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan: startup and shutdown events."""
    logger.info("🚀 LifeSphere AI backend starting up...")
    logger.info(f"   Environment: {settings.ENVIRONMENT}")
    logger.info(f"   Gemini Model: {settings.GEMINI_MODEL}")
    yield
    logger.info("🛑 LifeSphere AI backend shutting down...")


app = FastAPI(
    title="LifeSphere AI",
    description="Autonomous Multi-Agent Personal Decision Engine powered by Gemini",
    version="1.0.0",
    lifespan=lifespan,
)

# ─── CORS ────────────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── Routers ─────────────────────────────────────────────────────────────────
app.include_router(health.router, tags=["Health"])
app.include_router(analyze.router, prefix="/api", tags=["Analysis"])
app.include_router(history.router, prefix="/api", tags=["History"])


@app.get("/")
async def root():
    return {
        "app": "LifeSphere AI",
        "version": "1.0.0",
        "status": "running",
        "docs": "/docs",
    }
