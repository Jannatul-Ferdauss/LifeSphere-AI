"""
Gemini Service — Central client for all Gemini API communication.

Every agent calls this service instead of talking to google.generativeai directly.
This keeps API key management, retry logic, and token tracking in one place.
"""

import google.generativeai as genai
import json
import re
import logging
import time
from typing import Any, Dict, Optional

from app.core.config import settings
from app.core.exceptions import GeminiError

logger = logging.getLogger(__name__)


class GeminiService:
    """
    Singleton service that owns all Gemini API calls.

    Usage:
        gemini = GeminiService()
        result = await gemini.generate_json(prompt, system_instruction)
    """

    def __init__(self):
        if not settings.GEMINI_API_KEY:
            raise ValueError("GEMINI_API_KEY is not set in environment variables")

        genai.configure(api_key=settings.GEMINI_API_KEY)

        # Model config shared by all agents
        self.generation_config = genai.GenerationConfig(
            temperature=settings.GEMINI_TEMPERATURE,
            max_output_tokens=settings.GEMINI_MAX_OUTPUT_TOKENS,
            response_mime_type="application/json",   # Force JSON output always
        )

        self.model = genai.GenerativeModel(
            model_name=settings.GEMINI_MODEL,
            generation_config=self.generation_config,
        )

        self._total_tokens_used = 0
        logger.info(f"GeminiService initialized with model: {settings.GEMINI_MODEL}")

    def generate_json(
        self,
        user_prompt: str,
        system_instruction: str,
        agent_name: str = "unknown",
        max_retries: int = 3,
    ) -> Dict[str, Any]:
        """
        Call Gemini and return a parsed JSON dict.

        Args:
            user_prompt: The specific input for this agent
            system_instruction: The agent's role and output format instructions
            agent_name: Name for logging/error messages
            max_retries: Number of retry attempts on transient failures

        Returns:
            Parsed dict from Gemini's JSON response

        Raises:
            GeminiError: If all retries fail or response is unparseable
        """
        full_prompt = f"{system_instruction}\n\n---\n\nUser Input:\n{user_prompt}"

        for attempt in range(1, max_retries + 1):
            try:
                logger.info(f"[{agent_name}] Gemini call attempt {attempt}/{max_retries}")
                start = time.time()

                response = self.model.generate_content(full_prompt)

                elapsed = time.time() - start
                logger.info(f"[{agent_name}] Gemini responded in {elapsed:.2f}s")

                # Track token usage
                if hasattr(response, "usage_metadata") and response.usage_metadata:
                    tokens = response.usage_metadata.total_token_count or 0
                    self._total_tokens_used += tokens
                    logger.debug(f"[{agent_name}] Tokens used: {tokens} (total: {self._total_tokens_used})")

                # Extract and parse JSON
                raw_text = response.text.strip()
                return self._parse_json_response(raw_text, agent_name)

            except GeminiError:
                raise  # Don't retry parse errors

            except Exception as e:
                logger.warning(f"[{agent_name}] Attempt {attempt} failed: {e}")
                if attempt == max_retries:
                    raise GeminiError(
                        message=f"Gemini API failed after {max_retries} attempts: {str(e)}",
                        agent=agent_name,
                    )
                time.sleep(2 ** attempt)  # Exponential backoff: 2s, 4s, 8s

        raise GeminiError("Unreachable", agent=agent_name)  # Satisfy type checker

    def _parse_json_response(self, raw_text: str, agent_name: str) -> Dict[str, Any]:
        """
        Parse Gemini's text output as JSON.
        Handles edge cases where the model wraps JSON in markdown code blocks.
        """
        # Strip markdown code fences if present (```json ... ```)
        cleaned = re.sub(r"^```(?:json)?\s*", "", raw_text, flags=re.MULTILINE)
        cleaned = re.sub(r"\s*```$", "", cleaned, flags=re.MULTILINE)
        cleaned = cleaned.strip()

        try:
            return json.loads(cleaned)
        except json.JSONDecodeError as e:
            logger.error(f"[{agent_name}] JSON parse error. Raw text:\n{raw_text[:500]}")
            raise GeminiError(
                message=f"Failed to parse Gemini JSON response: {e}",
                agent=agent_name,
            )

    @property
    def total_tokens_used(self) -> int:
        return self._total_tokens_used


# Module-level singleton — import this in agents
gemini_service = GeminiService.__new__(GeminiService)
