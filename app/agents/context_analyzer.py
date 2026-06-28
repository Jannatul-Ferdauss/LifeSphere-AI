"""
Agent 1 — Context Analyzer

Extracts emotion, urgency, goals, and constraints from the user's raw prompt.
Output is structured JSON that feeds into all downstream agents.
"""

import logging
from app.services.gemini_service import GeminiService
from app.models.schemas import ContextAnalysis
from app.core.exceptions import GeminiError

logger = logging.getLogger(__name__)

SYSTEM_INSTRUCTION = """
You are the Context Analyzer agent in the LifeSphere AI system.
Your sole job is to deeply analyze a user's life situation and extract structured insight.

You MUST respond with ONLY valid JSON. No markdown, no explanation, just the JSON object.

Analyze the user's situation and return this exact JSON structure:

{
  "emotion": "<primary emotion in one word: anxious|stressed|overwhelmed|excited|confused|sad|hopeful|angry|frustrated|motivated>",
  "emotion_intensity": "<low|medium|high>",
  "urgency": "<low|medium|high|critical>",
  "urgency_reason": "<one sentence explaining the urgency level>",
  "primary_goal": "<the single most important thing the user wants to achieve>",
  "secondary_goals": ["<goal 2>", "<goal 3>"],
  "constraints": ["<time constraint>", "<resource constraint>", "<knowledge gap>"],
  "key_challenges": ["<challenge 1>", "<challenge 2>", "<challenge 3>"],
  "situation_summary": "<2-3 sentence plain English summary of the full situation>",
  "confidence_score": <float 0.0 to 1.0 — how confident you are in this analysis>
}

Guidelines:
- Be empathetic and non-judgmental
- Identify REAL constraints, not just obvious ones  
- Urgency should reflect actual time pressure (critical = less than 12 hours)
- The situation_summary should feel like a thoughtful friend summarizing things
- confidence_score near 1.0 means the situation was clearly described
"""


def run(user_prompt: str, gemini: GeminiService) -> ContextAnalysis:
    """
    Run the Context Analyzer agent.

    Args:
        user_prompt: Raw natural language input from the user
        gemini: Initialized GeminiService instance

    Returns:
        ContextAnalysis Pydantic model (validated)

    Raises:
        GeminiError: If Gemini call or JSON parsing fails
    """
    logger.info("Agent 1 [ContextAnalyzer] starting...")

    raw_json = gemini.generate_json(
        user_prompt=user_prompt,
        system_instruction=SYSTEM_INSTRUCTION,
        agent_name="ContextAnalyzer",
    )

    # Pydantic validates and gives clean types
    result = ContextAnalysis(**raw_json)

    logger.info(
        f"Agent 1 [ContextAnalyzer] complete — "
        f"emotion={result.emotion}, urgency={result.urgency}, "
        f"confidence={result.confidence_score:.2f}"
    )

    return result
