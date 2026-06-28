"""
History Routes — retrieve past analyses from Firestore.

GET /api/history?user_id=...      List of past sessions (summary)
GET /api/session/{session_id}     Full session data
DELETE /api/session/{session_id}  Delete a session
"""

import logging
from datetime import datetime
from fastapi import APIRouter, Query, Path
from typing import Optional

from app.models.schemas import HistoryResponse, HistoryItem, AnalyzeResponse
from app.services.firestore_service import firestore_service
from app.core.exceptions import http_error

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/history", response_model=HistoryResponse)
async def get_history(
    user_id: str = Query(..., description="Firebase user UID"),
    limit: int = Query(20, ge=1, le=50, description="Max sessions to return"),
):
    """
    Retrieve a user's analysis history, newest first.

    Returns summary cards — not full session data (use /api/session/{id} for that).
    """
    logger.info(f"GET /api/history | user={user_id} | limit={limit}")

    try:
        raw_items = firestore_service.get_user_history(user_id, limit=limit)
    except Exception as e:
        logger.error(f"History fetch failed: {e}")
        raise http_error(500, "Failed to retrieve history")

    items = []
    for item in raw_items:
        # Normalize Firestore timestamp to datetime
        created_at = item.get("created_at")
        if hasattr(created_at, "timestamp"):
            created_at = datetime.utcfromtimestamp(created_at.timestamp())
        elif not isinstance(created_at, datetime):
            created_at = datetime.utcnow()

        items.append(
            HistoryItem(
                session_id=item.get("session_id", ""),
                prompt=item.get("prompt", "")[:200],
                headline=item.get("headline", "Analysis complete"),
                emotion=item.get("emotion", ""),
                urgency=item.get("urgency", ""),
                tags=item.get("tags", []),
                created_at=created_at,
            )
        )

    return HistoryResponse(items=items, total=len(items))


@router.get("/session/{session_id}")
async def get_session(
    session_id: str = Path(..., description="Firestore session document ID"),
):
    """
    Retrieve the full analysis for a specific session.
    Used when a user clicks a history item to view the full breakdown.
    """
    logger.info(f"GET /api/session/{session_id}")

    try:
        session = firestore_service.get_session(session_id)
    except Exception as e:
        logger.error(f"Session fetch failed: {e}")
        raise http_error(500, "Failed to retrieve session")

    if not session:
        raise http_error(404, f"Session '{session_id}' not found")

    # Normalize timestamp
    created_at = session.get("created_at")
    if hasattr(created_at, "timestamp"):
        session["created_at"] = datetime.utcfromtimestamp(created_at.timestamp()).isoformat()

    return session


@router.delete("/session/{session_id}")
async def delete_session(
    session_id: str = Path(..., description="Session ID to delete"),
    user_id: str = Query(..., description="Firebase user UID (ownership check)"),
):
    """
    Delete a session from Firestore.
    Basic ownership check: user_id must match the session's owner.
    """
    logger.info(f"DELETE /api/session/{session_id} | user={user_id}")

    # Verify ownership before deleting
    try:
        session = firestore_service.get_session(session_id)
    except Exception as e:
        raise http_error(500, "Failed to verify session ownership")

    if not session:
        raise http_error(404, "Session not found")

    if session.get("user_id") != user_id:
        raise http_error(403, "You don't have permission to delete this session")

    success = firestore_service.delete_session(session_id, user_id)

    if not success:
        raise http_error(500, "Failed to delete session")

    return {"success": True, "deleted_session_id": session_id}
