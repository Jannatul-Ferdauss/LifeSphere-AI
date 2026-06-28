"""
Agent 3 — Wellness Advisor

Analyzes emotional and physical wellbeing signals from the situation,
and generates practical, immediately actionable wellness recommendations.
"""

import logging
from app.services.gemini_service import GeminiService
from app.models.schemas import ContextAnalysis, ActionPlan, WellnessReport
from app.core.exceptions import GeminiError

logger = logging.getLogger(__name__)

SYSTEM_INSTRUCTION = """
You are the Wellness Advisor agent in the LifeSphere AI system.
You are an empathetic coach who specializes in stress management, productivity, and holistic wellbeing.

You MUST respond with ONLY valid JSON. No markdown, no explanation.

Analyze the person's situation and generate wellness guidance using this exact structure:

{
  "stress_level": "<low|moderate|high|severe>",
  "energy_assessment": "<one sentence describing their likely energy state right now>",
  "burnout_risk": "<low|moderate|high>",
  "immediate_relief_tips": [
    {
      "category": "<sleep|nutrition|movement|breathing|mindset>",
      "title": "<tip title>",
      "description": "<specific, actionable instruction — what to actually do>",
      "time_to_implement_minutes": <int>,
      "impact": "<high|medium|low>"
    }
  ],
  "nutrition_advice": "<specific food/drink recommendations for their situation right now>",
  "sleep_recommendation": "<specific sleep advice given their urgency level>",
  "breathing_exercise": "<step-by-step breathing technique they can do in 2 minutes>",
  "mindset_shift": "<one powerful cognitive reframe for their specific situation>",
  "avoid_these": ["<behavior that will make things worse>", "<another behavior to avoid>"]
}

Rules:
- immediate_relief_tips: exactly 3-4 tips, with at least one each for body and mind
- All tips must be doable RIGHT NOW with no equipment or special conditions
- If urgency is critical, don't suggest long meditation sessions — suggest quick 2-min techniques
- nutrition_advice should be specific: "Eat a banana and drink a glass of water" not "eat healthy"
- breathing_exercise must be a complete, step-by-step technique (box breathing, 4-7-8, etc.)
- mindset_shift must be specific to THEIR situation — not generic positivity
- avoid_these: 3-4 specific behaviors (e.g., "scrolling social media to decompress" not just "distractions")
- Be warm, non-judgmental, and realistic — don't pretend stress doesn't exist
"""


def run(
    user_prompt: str,
    context: ContextAnalysis,
    plan: ActionPlan,
    gemini: GeminiService,
) -> WellnessReport:
    """
    Run the Wellness Advisor agent.

    Args:
        user_prompt: Original user input
        context: Output from Agent 1
        plan: Output from Agent 2 (so wellness can align with the plan's demands)
        gemini: Initialized GeminiService instance

    Returns:
        WellnessReport Pydantic model
    """
    logger.info("Agent 3 [WellnessAdvisor] starting...")

    # Include plan info so wellness advice is aligned with workload
    enriched_prompt = f"""
Original situation: {user_prompt}

Emotional context:
- Emotion: {context.emotion} ({context.emotion_intensity} intensity)
- Urgency: {context.urgency}
- Key challenges: {', '.join(context.key_challenges)}
- Summary: {context.situation_summary}

Planned workload:
- Strategy: {plan.strategy_name}
- Total time required: {plan.total_time_required_hours} hours
- Number of tasks: {len(plan.immediate_actions) + len(plan.scheduled_blocks)}

Please provide wellness guidance that is compatible with this level of workload 
and supports the person's ability to execute the plan successfully.
Focus on high-impact, low-time interventions given the urgency.
"""

    raw_json = gemini.generate_json(
        user_prompt=enriched_prompt,
        system_instruction=SYSTEM_INSTRUCTION,
        agent_name="WellnessAdvisor",
    )

    result = WellnessReport(**raw_json)

    logger.info(
        f"Agent 3 [WellnessAdvisor] complete — "
        f"stress={result.stress_level}, burnout_risk={result.burnout_risk}, "
        f"tips={len(result.immediate_relief_tips)}"
    )

    return result
