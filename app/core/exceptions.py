"""
Custom Exceptions — clean error handling across the app.
"""

from fastapi import HTTPException


class GeminiError(Exception):
    """Raised when Gemini API call fails."""
    def __init__(self, message: str, agent: str = "unknown"):
        self.message = message
        self.agent = agent
        super().__init__(self.message)


class FirestoreError(Exception):
    """Raised when Firestore read/write fails."""
    pass


class OrchestrationError(Exception):
    """Raised when the multi-agent orchestration pipeline fails."""
    pass


class ValidationError(Exception):
    """Raised when input validation fails."""
    pass


def http_error(status_code: int, detail: str) -> HTTPException:
    """Helper to create HTTPException with consistent format."""
    return HTTPException(status_code=status_code, detail={"error": detail})
