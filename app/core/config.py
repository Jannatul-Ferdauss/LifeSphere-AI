"""
Core Configuration
All settings loaded from environment variables with sensible defaults.
"""

from pydantic_settings import BaseSettings
from typing import List
import os


class Settings(BaseSettings):
    # ─── App ─────────────────────────────────────────────────────────────────
    ENVIRONMENT: str = "development"
    SECRET_KEY: str = "change-me-in-production"

    # ─── Gemini ──────────────────────────────────────────────────────────────
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.0-flash"          # Fast + cheap for hackathon
    GEMINI_TEMPERATURE: float = 0.7
    GEMINI_MAX_OUTPUT_TOKENS: int = 2048

    # ─── Firebase / Firestore ────────────────────────────────────────────────
    FIREBASE_PROJECT_ID: str = ""
    GOOGLE_APPLICATION_CREDENTIALS: str = ""        # Path to service account JSON

    # ─── CORS ────────────────────────────────────────────────────────────────
    ALLOWED_ORIGINS: List[str] = [
        "http://localhost:5173",                    # Vite dev server
        "http://localhost:3000",
        "https://*.web.app",                        # Firebase Hosting
        "https://*.firebaseapp.com",
    ]

    # ─── Rate Limiting ───────────────────────────────────────────────────────
    MAX_REQUESTS_PER_MINUTE: int = 20

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True


settings = Settings()
