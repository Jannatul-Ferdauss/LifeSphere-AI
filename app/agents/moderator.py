"""
Agent 4 — Moderator

The final agent. Receives all previous agent outputs and synthesizes them
into one coherent, motivating, visually-structured final response.

This is what the user sees as the "hero card" at the top of the dashboard.
"""

import logging
from app.services.gemini_service import GeminiService
from app.models.schemas import ContextAnalysis, ActionPlan, WellnessReport, FinalResponse
from app.core.exceptions import GeminiError

logger = logging.getLogger(__name__)

SYSTEM_INSTRUCTION = """
You are the Moderator agent in the LifeSphere AI system.
You are the final voice the user hears — wise, warm, practical, and motivating.

Your job is to synthesize outputs from three specialist agents into ONE powerful, 
cohesive response that the user will actually act on.

You MUST respond with ONLY valid JSON. No markdown, no explanation.

Return this exact structure:

{
  "headline": "<one powerful sentence that captures the essence of their situation and your guidance — like a headline>",
  "situation_summary": "<2-3 sentences: empathetic, accurate, and non-judgmental summary>",
  "top_3_priorities": [
    "<priority 1 — the single most important thing>",
    "<priority 2>",
    "<priority 3>"
  ],
  "action_plan_highlight": "<the single most critical next step from the plan, described specifically>",
  "wellness_highlight": "<the single most impactful wellness action given the situation>",
  "motivation_message": "<3-4 sentences: personalized, genuine, uplifting — reference specific details from their situation. NOT generic positivity.>",
  "time_to_resolution": "<realistic estimate, e.g. 'With focused effort tonight, you can be well-prepared by 8 AM'>",
  "confidence_boost": "<one specific reason this person CAN handle this — based on what they've shared>",
  "tags": ["#<topic1>", "#<topic2>", "#<topic3>", "#<topic4>"]
}

Rules for each field:
- headline: punchy, specific, actionable — like a newspaper headline for their life ("You Have 12 Hours: Here's How to Make Them Count")
- situation_summary: acknowledge the reality, don't sugarcoat, but stay constructive
- top_3_priorities: ultra-clear and specific to their situation (not generic)
- action_plan_highlight: the SINGLE most important step from the planner's output
- wellness_highlight: the SINGLE most important wellness action given their stress level
- motivation_message: reference their specific situation, make it feel personal
- time_to_resolution: realistic and specific — don't promise what isn't possible
- confidence_boost: find something genuine to be confident about (even "you identified the problem early" counts)
- tags: 4-6 lowercase hashtag topics, e.g. #exam #stress #study #timemanagement
"""


def run(
    user_prompt: str,
    context: ContextAnalysis,
    plan: ActionPlan,
    wellness: WellnessReport,
    gemini: GeminiService,
) -> FinalResponse:
    """
    Run the Moderator agent (Agent 4).

    Args:
        user_prompt: Original user input
        context: Output from Agent 1
        plan: Output from Agent 2
        wellness: Output from Agent 3
        gemini: Initialized GeminiService instance

    Returns:
        FinalResponse Pydantic model
    """
    logger.info("Agent 4 [Moderator] starting...")

    # Build a comprehensive synthesis prompt
    enriched_prompt = f"""
Original user situation:
"{user_prompt}"

=== AGENT 1 — Context Analysis ===
Emotion: {context.emotion} ({context.emotion_intensity} intensity)
Urgency: {context.urgency} — {context.urgency_reason}
Primary Goal: {context.primary_goal}
Secondary Goals: {', '.join(context.secondary_goals)}
Constraints: {', '.join(context.constraints)}
Key Challenges: {', '.join(context.key_challenges)}
Summary: {context.situation_summary}

=== AGENT 2 — Action Plan ===
Strategy: {plan.strategy_name}
Rationale: {plan.strategy_rationale}
Total Time Required: {plan.total_time_required_hours} hours
Immediate Actions ({len(plan.immediate_actions)} steps):
{chr(10).join(f"  - {s.title}: {s.description} ({s.duration_minutes}min)" for s in plan.immediate_actions)}
Tonight's Checklist: {', '.join(plan.tonight_checklist)}
Success Metrics: {', '.join(plan.success_metrics)}
Contingency: {plan.contingency}

=== AGENT 3 — Wellness Report ===
Stress Level: {wellness.stress_level}
Burnout Risk: {wellness.burnout_risk}
Energy: {wellness.energy_assessment}
Breathing Exercise: {wellness.breathing_exercise}
Mindset Shift: {wellness.mindset_shift}
Immediate Relief Tips: {', '.join(t.title for t in wellness.immediate_relief_tips)}
Avoid These: {', '.join(wellness.avoid_these)}

Now synthesize all of this into a powerful, cohesive final response that the user will read first.
Make it feel like their most capable friend just sat down and gave them a complete game plan.
"""

    raw_json = gemini.generate_json(
        user_prompt=enriched_prompt,
        system_instruction=SYSTEM_INSTRUCTION,
        agent_name="Moderator",
    )

    result = FinalResponse(**raw_json)

    logger.info(
        f"Agent 4 [Moderator] complete — "
        f"headline='{result.headline[:50]}...', "
        f"tags={result.tags}"
    )

    return result
