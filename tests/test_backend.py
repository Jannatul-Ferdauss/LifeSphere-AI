"""
Tests for LifeSphere AI Backend.

Run with: pytest tests/ -v
Requires: GEMINI_API_KEY set in .env (integration tests call real API)
"""

import pytest
import os
from unittest.mock import MagicMock, patch
from fastapi.testclient import TestClient

# Set test environment before importing app
os.environ.setdefault("GEMINI_API_KEY", "test-key")
os.environ.setdefault("FIREBASE_PROJECT_ID", "")
os.environ.setdefault("ENVIRONMENT", "test")

from app.main import app
from app.models.schemas import ContextAnalysis, ActionPlan, WellnessReport, FinalResponse

client = TestClient(app)


# ─── Health Check ─────────────────────────────────────────────────────────────

def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "timestamp" in data


def test_root():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["app"] == "LifeSphere AI"


# ─── Schema Validation ────────────────────────────────────────────────────────

def test_context_analysis_schema():
    """ContextAnalysis Pydantic model validates correctly."""
    data = {
        "emotion": "anxious",
        "emotion_intensity": "high",
        "urgency": "critical",
        "urgency_reason": "Exam is tomorrow morning",
        "primary_goal": "Pass the exam",
        "secondary_goals": ["Reduce stress", "Get some sleep"],
        "constraints": ["Only 8 hours available", "No tutor access"],
        "key_challenges": ["Large syllabus", "Stressed mindset"],
        "situation_summary": "User has an exam tomorrow and hasn't studied.",
        "confidence_score": 0.92,
    }
    model = ContextAnalysis(**data)
    assert model.emotion == "anxious"
    assert model.urgency == "critical"
    assert model.confidence_score == 0.92


def test_analyze_request_validation():
    """API rejects prompts that are too short."""
    response = client.post("/api/analyze", json={"prompt": "help"})
    assert response.status_code == 422  # Pydantic validation error


def test_analyze_request_empty_prompt():
    """API rejects empty prompts."""
    response = client.post("/api/analyze", json={"prompt": "   "})
    assert response.status_code in [400, 422]


# ─── Mock Integration Tests ───────────────────────────────────────────────────

MOCK_CONTEXT = {
    "emotion": "stressed",
    "emotion_intensity": "high",
    "urgency": "critical",
    "urgency_reason": "Exam is in less than 12 hours",
    "primary_goal": "Pass the exam",
    "secondary_goals": ["Manage stress"],
    "constraints": ["Limited time", "Unprepared"],
    "key_challenges": ["Too much content", "Anxiety"],
    "situation_summary": "User is stressed about an imminent exam.",
    "confidence_score": 0.9,
}

MOCK_PLAN = {
    "total_time_required_hours": 6.0,
    "strategy_name": "The Focused Sprint",
    "strategy_rationale": "Maximum focus in minimum time",
    "immediate_actions": [{
        "step_number": 1,
        "title": "Review key topics",
        "description": "Focus on chapters most likely to appear",
        "duration_minutes": 60,
        "priority": "critical",
        "category": "study",
        "is_immediate": True,
    }],
    "scheduled_blocks": [],
    "tonight_checklist": ["Review notes", "Do practice problems"],
    "tomorrow_checklist": ["Eat breakfast", "Arrive early"],
    "success_metrics": ["Covered 80% of material"],
    "contingency": "Focus only on high-probability topics",
}

MOCK_WELLNESS = {
    "stress_level": "high",
    "energy_assessment": "Depleted but manageable",
    "burnout_risk": "moderate",
    "immediate_relief_tips": [{
        "category": "breathing",
        "title": "Box breathing",
        "description": "Inhale 4s, hold 4s, exhale 4s",
        "time_to_implement_minutes": 2,
        "impact": "high",
    }],
    "nutrition_advice": "Drink water and eat a banana now",
    "sleep_recommendation": "Sleep by 2 AM, wake at 7 AM",
    "breathing_exercise": "4-7-8 breathing: inhale 4s, hold 7s, exhale 8s",
    "mindset_shift": "You know more than you think you do",
    "avoid_these": ["Social media", "All-nighter"],
}

MOCK_FINAL = {
    "headline": "You Have 8 Hours — Here's How to Ace Tomorrow",
    "situation_summary": "Tight timeline but absolutely manageable with focused effort.",
    "top_3_priorities": ["Start studying now", "Take breaks", "Sleep at 2AM"],
    "action_plan_highlight": "Do 4 focused 90-minute study blocks starting now",
    "wellness_highlight": "Do 2-min box breathing before starting",
    "motivation_message": "Thousands of students have been in exactly this position and passed. You can too.",
    "time_to_resolution": "8 hours of focused effort",
    "confidence_boost": "You identified the problem and took action — that is the hardest step.",
    "tags": ["#exam", "#stress", "#study", "#timemanagement"],
}


@patch("app.services.orchestrator.orchestrator.run")
def test_analyze_endpoint_success(mock_run):
    """POST /api/analyze returns 200 with correct structure."""
    from app.models.schemas import AnalyzeResponse, ContextAnalysis, ActionPlan, WellnessReport, FinalResponse
    from datetime import datetime

    mock_run.return_value = AnalyzeResponse(
        session_id="test-session-123",
        prompt="I have my exam tomorrow and haven't studied",
        context=ContextAnalysis(**MOCK_CONTEXT),
        plan=ActionPlan(**MOCK_PLAN),
        wellness=WellnessReport(**MOCK_WELLNESS),
        final=FinalResponse(**MOCK_FINAL),
        processing_time_seconds=15.3,
        created_at=datetime.utcnow(),
    )

    response = client.post("/api/analyze", json={
        "prompt": "I have my exam tomorrow and haven't studied, I'm stressed",
        "user_id": "test-user-123",
    })

    assert response.status_code == 200
    data = response.json()
    assert "session_id" in data
    assert "context" in data
    assert "plan" in data
    assert "wellness" in data
    assert "final" in data
    assert data["context"]["emotion"] == "stressed"
    assert data["final"]["headline"] == "You Have 8 Hours — Here's How to Ace Tomorrow"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
