"""
Firestore Service — All database operations for LifeSphere AI.

Collections:
  analyses/{session_id}         Full session (prompt + all agent outputs)
  users/{user_id}/history/      References to user's sessions (for history page)
"""

import logging
from datetime import datetime
from typing import Optional, List, Dict, Any
from uuid import uuid4

from app.core.config import settings
from app.core.exceptions import FirestoreError

logger = logging.getLogger(__name__)


def _get_firestore_client():
    """
    Lazy-load Firestore client.
    Returns None gracefully if credentials aren't configured (dev mode).
    """
    if not settings.FIREBASE_PROJECT_ID:
        logger.warning("FIREBASE_PROJECT_ID not set — Firestore persistence disabled")
        return None

    try:
        from google.cloud import firestore
        return firestore.Client(project=settings.FIREBASE_PROJECT_ID)
    except Exception as e:
        logger.error(f"Failed to initialize Firestore client: {e}")
        return None


class FirestoreService:
    """
    All Firestore read/write operations.

    Gracefully degrades: if Firestore is unavailable, operations are no-ops
    and the API still works — just without persistence.
    """

    def __init__(self):
        self._db = None  # Lazy-initialized on first use

    @property
    def db(self):
        if self._db is None:
            self._db = _get_firestore_client()
        return self._db

    def save_analysis(
        self,
        session_id: str,
        user_id: Optional[str],
        prompt: str,
        context: Dict[str, Any],
        plan: Dict[str, Any],
        wellness: Dict[str, Any],
        final: Dict[str, Any],
        processing_time: float,
    ) -> str:
        """
        Save a full analysis session to Firestore.

        Returns the session_id (Firestore document ID).
        """
        if not self.db:
            logger.warning(f"Firestore unavailable — skipping save for session {session_id}")
            return session_id

        try:
            doc_data = {
                "session_id": session_id,
                "user_id": user_id or "anonymous",
                "prompt": prompt,
                "context": context,
                "plan": plan,
                "wellness": wellness,
                "final": final,
                "processing_time_seconds": processing_time,
                "created_at": datetime.utcnow(),
                # Index fields for efficient querying
                "emotion": context.get("emotion", ""),
                "urgency": context.get("urgency", ""),
                "tags": final.get("tags", []),
                "headline": final.get("headline", ""),
            }

            # Save to main analyses collection
            self.db.collection("analyses").document(session_id).set(doc_data)

            # Save reference to user's personal history (if authenticated)
            if user_id:
                ref_data = {
                    "session_id": session_id,
                    "prompt": prompt[:200],          # Truncate for list views
                    "headline": final.get("headline", ""),
                    "emotion": context.get("emotion", ""),
                    "urgency": context.get("urgency", ""),
                    "tags": final.get("tags", []),
                    "created_at": datetime.utcnow(),
                }
                (
                    self.db.collection("users")
                    .document(user_id)
                    .collection("history")
                    .document(session_id)
                    .set(ref_data)
                )

            logger.info(f"Session {session_id} saved to Firestore for user {user_id or 'anonymous'}")
            return session_id

        except Exception as e:
            logger.error(f"Firestore save failed for session {session_id}: {e}")
            raise FirestoreError(f"Failed to save session: {e}")

    def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve a full analysis session by ID."""
        if not self.db:
            return None

        try:
            doc = self.db.collection("analyses").document(session_id).get()
            return doc.to_dict() if doc.exists else None
        except Exception as e:
            logger.error(f"Firestore get failed for session {session_id}: {e}")
            raise FirestoreError(f"Failed to retrieve session: {e}")

    def get_user_history(
        self,
        user_id: str,
        limit: int = 20,
    ) -> List[Dict[str, Any]]:
        """
        Retrieve a user's analysis history, newest first.

        Returns list of summary dicts (not full sessions).
        """
        if not self.db:
            return []

        try:
            docs = (
                self.db.collection("users")
                .document(user_id)
                .collection("history")
                .order_by("created_at", direction="DESCENDING")
                .limit(limit)
                .stream()
            )
            return [doc.to_dict() for doc in docs]

        except Exception as e:
            logger.error(f"Firestore history query failed for user {user_id}: {e}")
            raise FirestoreError(f"Failed to retrieve history: {e}")

    def delete_session(self, session_id: str, user_id: str) -> bool:
        """Delete a session (user can clean up their history)."""
        if not self.db:
            return False

        try:
            self.db.collection("analyses").document(session_id).delete()
            (
                self.db.collection("users")
                .document(user_id)
                .collection("history")
                .document(session_id)
                .delete()
            )
            logger.info(f"Session {session_id} deleted")
            return True
        except Exception as e:
            logger.error(f"Firestore delete failed: {e}")
            return False


# Module-level singleton
firestore_service = FirestoreService()
