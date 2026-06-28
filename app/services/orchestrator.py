"""
Orchestrator — Coordinates the 4-agent pipeline for LifeSphere AI.

Flow:
  User Prompt
      │
      ▼
  Agent 1: Context Analyzer  →  ContextAnalysis
      │
      ▼
  Agent 2: Planner           →  ActionPlan
      │
      ▼
  Agent 3: Wellness Advisor  →  WellnessReport
      │
      ▼
  Agent 4: Moderator         →  FinalResponse
      │
      ▼
  Firestore Save + Return AnalyzeResponse

All Gemini calls are sequential (not parallel) so that each agent
can use the structured output of the previous agent.
"""

import logging
import time
from uuid import uuid4
from typing import Optional, Callable, Dict, Any

from app.services.gemini_service import GeminiService
from app.services.firestore_service import firestore_service
from app.models.schemas import AnalyzeResponse
from app.agents import context_analyzer, planner, wellness_advisor, moderator
from app.core.exceptions import OrchestrationError, GeminiError

logger = logging.getLogger(__name__)

# Progress callback type: (step, agent_name, status, message) -> None
ProgressCallback = Optional[Callable[[int, str, str, str], None]]


class Orchestrator:
    """
    Manages the sequential execution of all four Gemini agents.

    Each call to `run()` creates a new GeminiService instance,
    executes all four agents in order, saves to Firestore, and
    returns the complete AnalyzeResponse.
    """

    def run(
        self,
        prompt: str,
        user_id: Optional[str] = None,
        user_name: Optional[str] = None,
        on_progress: ProgressCallback = None,
    ) -> AnalyzeResponse:
        """
        Execute the full multi-agent pipeline.

        Args:
            prompt: Raw user input
            user_id: Firebase UID (for Firestore persistence)
            user_name: Display name (for personalization in prompts)
            on_progress: Optional callback for streaming progress updates

        Returns:
            Complete AnalyzeResponse with all agent outputs

        Raises:
            OrchestrationError: If any agent fails critically
        """
        session_id = str(uuid4())
        start_time = time.time()
        gemini = GeminiService()

        # Personalize prompt if user name is available
        effective_prompt = prompt
        if user_name:
            effective_prompt = f"[User: {user_name}]\n\n{prompt}"

        logger.info(
            f"Orchestration started | session={session_id} | user={user_id or 'anon'}"
        )

        def _progress(step: int, agent: str, status: str, msg: str):
            if on_progress:
                on_progress(step, agent, status, msg)
            logger.info(f"[Step {step}/4] {agent}: {status} — {msg}")

        try:
            # ── Agent 1: Context Analyzer ─────────────────────────────────
            _progress(1, "Context Analyzer", "running", "Analyzing your situation...")
            context = context_analyzer.run(effective_prompt, gemini)
            _progress(1, "Context Analyzer", "completed", f"Detected: {context.emotion} emotion, {context.urgency} urgency")

            # ── Agent 2: Planner ──────────────────────────────────────────
            _progress(2, "Planner", "running", "Building your personalized action plan...")
            plan = planner.run(effective_prompt, context, gemini)
            _progress(2, "Planner", "completed", f"Strategy: '{plan.strategy_name}' — {len(plan.immediate_actions + plan.scheduled_blocks)} steps")

            # ── Agent 3: Wellness Advisor ─────────────────────────────────
            _progress(3, "Wellness Advisor", "running", "Analyzing your wellbeing...")
            wellness = wellness_advisor.run(effective_prompt, context, plan, gemini)
            _progress(3, "Wellness Advisor", "completed", f"Stress: {wellness.stress_level}, burnout risk: {wellness.burnout_risk}")

            # ── Agent 4: Moderator ────────────────────────────────────────
            _progress(4, "Moderator", "running", "Synthesizing your complete game plan...")
            final = moderator.run(effective_prompt, context, plan, wellness, gemini)
            _progress(4, "Moderator", "completed", f"Ready! '{final.headline[:60]}...'")

        except GeminiError as e:
            logger.error(f"Agent failed in orchestration: {e.agent} — {e.message}")
            raise OrchestrationError(
                f"Agent '{e.agent}' failed: {e.message}"
            )
        except Exception as e:
            logger.error(f"Unexpected orchestration error: {e}", exc_info=True)
            raise OrchestrationError(f"Orchestration failed: {str(e)}")

        processing_time = time.time() - start_time
        logger.info(
            f"Orchestration complete | session={session_id} | "
            f"time={processing_time:.2f}s | tokens_used={gemini.total_tokens_used}"
        )

        # ── Save to Firestore ─────────────────────────────────────────────
        try:
            firestore_service.save_analysis(
                session_id=session_id,
                user_id=user_id,
                prompt=prompt,
                context=context.model_dump(),
                plan=plan.model_dump(),
                wellness=wellness.model_dump(),
                final=final.model_dump(),
                processing_time=processing_time,
            )
        except Exception as e:
            # Don't fail the whole request if Firestore save fails
            logger.error(f"Firestore save failed (non-fatal): {e}")

        return AnalyzeResponse(
            session_id=session_id,
            prompt=prompt,
            context=context,
            plan=plan,
            wellness=wellness,
            final=final,
            processing_time_seconds=round(processing_time, 2),
        )


# Module-level singleton
orchestrator = Orchestrator()
