"""
Agent 2 — Planner

Receives context analysis and generates a detailed, time-blocked action plan.
Accounts for urgency level and constraints from Agent 1.
"""

import logging
import json
from app.services.gemini_service import GeminiService
from app.models.schemas import ContextAnalysis, ActionPlan
from app.core.exceptions import GeminiError

logger = logging.getLogger(__name__)

SYSTEM_INSTRUCTION = """
You are the Planner agent in the LifeSphere AI system.
You receive a structured context analysis and create a highly personalized action plan.

You MUST respond with ONLY valid JSON. No markdown, no explanation.

Create a practical, time-realistic action plan using this exact structure:

{
  "total_time_required_hours": <realistic float>,
  "strategy_name": "<short motivating name for this plan, e.g. 'The Focused Sprint'>",
  "strategy_rationale": "<1-2 sentences: why this strategy fits this specific situation>",
  "immediate_actions": [
    {
      "step_number": 1,
      "title": "<action title>",
      "description": "<what exactly to do and how>",
      "duration_minutes": <int>,
      "priority": "<critical|high|medium|low>",
      "category": "<study|health|planning|admin|other>",
      "is_immediate": true
    }
  ],
  "scheduled_blocks": [
    {
      "step_number": 2,
      "title": "<block title>",
      "description": "<what to do in this block>",
      "duration_minutes": <int>,
      "priority": "<critical|high|medium|low>",
      "category": "<study|health|planning|admin|other>",
      "is_immediate": false
    }
  ],
  "tonight_checklist": ["<task 1>", "<task 2>", "<task 3>"],
  "tomorrow_checklist": ["<task 1>", "<task 2>"],
  "success_metrics": ["<how to know you are on track>"],
  "contingency": "<what to do if things don't go according to plan>"
}

Rules:
- immediate_actions: 2-4 steps, things to do in the NEXT 30 minutes
- scheduled_blocks: 3-6 steps, the full plan laid out in order
- Be specific: not "study math" but "do practice problems from Chapter 5 focusing on integration techniques"
- Duration must be realistic — don't compress 8 hours of work into 2
- Account for breaks (add a 10 min break every 90 min of focused work)
- If urgency is critical, prioritize ruthlessly — cut non-essentials
- tonight_checklist should have 3-5 concrete items
- success_metrics must be observable, not vague
"""


def run(
    user_prompt: str,
    context: ContextAnalysis,
    gemini: GeminiService,
) -> ActionPlan:
    """
    Run the Planner agent.

    Args:
        user_prompt: Original user input (for full context)
        context: Validated output from Agent 1
        gemini: Initialized GeminiService instance

    Returns:
        ActionPlan Pydantic model

    Raises:
        GeminiError: If Gemini call fails
    """
    logger.info("Agent 2 [Planner] starting...")

    # Build an enriched prompt combining user input + context analysis
    enriched_prompt = f"""
Original situation: {user_prompt}

Context Analysis from previous agent:
- Emotion: {context.emotion} (intensity: {context.emotion_intensity})
- Urgency: {context.urgency} — {context.urgency_reason}
- Primary Goal: {context.primary_goal}
- Secondary Goals: {', '.join(context.secondary_goals)}
- Constraints: {', '.join(context.constraints)}
- Key Challenges: {', '.join(context.key_challenges)}
- Summary: {context.situation_summary}

Generate a personalized action plan that directly addresses these specific constraints and challenges.
"""

    raw_json = gemini.generate_json(
        user_prompt=enriched_prompt,
        system_instruction=SYSTEM_INSTRUCTION,
        agent_name="Planner",
    )

    result = ActionPlan(**raw_json)

    logger.info(
        f"Agent 2 [Planner] complete — "
        f"strategy='{result.strategy_name}', "
        f"total_hours={result.total_time_required_hours}, "
        f"steps={len(result.immediate_actions) + len(result.scheduled_blocks)}"
    )

    return result
