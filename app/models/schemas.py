"""
Pydantic Models — request and response schemas for the entire API.
"""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime


# ─── Request Models ───────────────────────────────────────────────────────────

class AnalyzeRequest(BaseModel):
    prompt: str = Field(
        ...,
        min_length=10,
        max_length=2000,
        description="The user's life problem or situation in natural language",
        examples=["I have my exam tomorrow, I haven't studied, I'm stressed and don't know where to start."]
    )
    user_id: Optional[str] = Field(
        None,
        description="Firebase user UID for saving to Firestore (optional for anonymous)"
    )
    user_name: Optional[str] = Field(None, description="Display name for personalization")


# ─── Agent Output Models ──────────────────────────────────────────────────────

class ContextAnalysis(BaseModel):
    """Output from Agent 1 — Context Analyzer."""
    emotion: str = Field(description="Primary emotion detected, e.g. 'anxious'")
    emotion_intensity: str = Field(description="low | medium | high")
    urgency: str = Field(description="low | medium | high | critical")
    urgency_reason: str = Field(description="Why this urgency level was assigned")
    primary_goal: str = Field(description="The core thing the user wants to achieve")
    secondary_goals: List[str] = Field(default=[], description="Supporting goals")
    constraints: List[str] = Field(description="Time, resource, or knowledge constraints")
    key_challenges: List[str] = Field(description="Main obstacles identified")
    situation_summary: str = Field(description="One-paragraph plain-English summary")
    confidence_score: float = Field(ge=0.0, le=1.0, description="Model confidence 0–1")


class ActionStep(BaseModel):
    """A single step in the action plan."""
    step_number: int
    title: str
    description: str
    duration_minutes: int
    priority: str = Field(description="critical | high | medium | low")
    category: str = Field(description="study | health | planning | admin | other")
    is_immediate: bool = Field(description="Should be done in the next 30 minutes")


class ActionPlan(BaseModel):
    """Output from Agent 2 — Planner."""
    total_time_required_hours: float
    strategy_name: str = Field(description="Short catchy name for this plan")
    strategy_rationale: str = Field(description="Why this approach was chosen")
    immediate_actions: List[ActionStep] = Field(description="Do these right now")
    scheduled_blocks: List[ActionStep] = Field(description="Time-blocked schedule")
    tonight_checklist: List[str] = Field(description="Things to do tonight")
    tomorrow_checklist: List[str] = Field(description="Things to do tomorrow")
    success_metrics: List[str] = Field(description="How to know the plan is working")
    contingency: str = Field(description="What to do if the plan falls behind")


class WellnessTip(BaseModel):
    """A single wellness recommendation."""
    category: str = Field(description="sleep | nutrition | movement | breathing | mindset")
    title: str
    description: str
    time_to_implement_minutes: int
    impact: str = Field(description="high | medium | low")


class WellnessReport(BaseModel):
    """Output from Agent 3 — Wellness Advisor."""
    stress_level: str = Field(description="low | moderate | high | severe")
    energy_assessment: str
    burnout_risk: str = Field(description="low | moderate | high")
    immediate_relief_tips: List[WellnessTip]
    nutrition_advice: str
    sleep_recommendation: str
    breathing_exercise: str = Field(description="Quick exercise the user can do now")
    mindset_shift: str = Field(description="Cognitive reframe for their situation")
    avoid_these: List[str] = Field(description="Behaviors that will make things worse")


class FinalResponse(BaseModel):
    """Output from Agent 4 — Moderator. The polished synthesis."""
    headline: str = Field(description="Powerful one-liner for the user's situation")
    situation_summary: str
    top_3_priorities: List[str]
    action_plan_highlight: str = Field(description="The single most important next step")
    wellness_highlight: str
    motivation_message: str = Field(description="Personalized, uplifting message")
    time_to_resolution: str = Field(description="Realistic estimate, e.g. '6 hours of focused work'")
    confidence_boost: str = Field(description="Why this person CAN handle this")
    tags: List[str] = Field(description="Topic tags like #exam #stress #study")


# ─── Full Analysis Response ───────────────────────────────────────────────────

class AnalysisProgress(BaseModel):
    """Server-sent event payload for streaming progress updates."""
    step: int
    total_steps: int
    agent_name: str
    status: str = Field(description="running | completed | error")
    message: str


class AnalyzeResponse(BaseModel):
    """Full response from POST /api/analyze."""
    session_id: str = Field(description="Firestore document ID for this session")
    prompt: str
    context: ContextAnalysis
    plan: ActionPlan
    wellness: WellnessReport
    final: FinalResponse
    processing_time_seconds: float
    created_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat()}


# ─── History Models ───────────────────────────────────────────────────────────

class HistoryItem(BaseModel):
    """A summary of a past analysis session (for the history page)."""
    session_id: str
    prompt: str
    headline: str
    emotion: str
    urgency: str
    tags: List[str]
    created_at: datetime

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat()}


class HistoryResponse(BaseModel):
    """Response from GET /api/history."""
    items: List[HistoryItem]
    total: int
