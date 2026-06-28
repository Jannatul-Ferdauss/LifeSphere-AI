"""
Health Check Route — GET /health

Used by Cloud Run health probes and monitoring.
"""

from fastapi import APIRouter
from datetime import datetime
from app.core.config import settings

router = APIRouter()


@router.get("/health")
async def health_check():
    """
    Health check endpoint.
    Cloud Run uses this to verify the container is running.
    """
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "environment": settings.ENVIRONMENT,
        "gemini_model": settings.GEMINI_MODEL,
        "firestore_project": settings.FIREBASE_PROJECT_ID or "not configured",
        "version": "1.0.0",
    }
