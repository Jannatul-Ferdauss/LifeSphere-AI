"""
Analyze Route — POST /api/analyze

Main endpoint: receives user prompt, runs 4-agent pipeline, returns full analysis.
Supports both regular JSON responses and Server-Sent Events (SSE) for live progress.
"""

import logging
import json
from fastapi import APIRouter, HTTPException, BackgroundTasks
from fastapi.responses import StreamingResponse
from typing import AsyncGenerator

from app.models.schemas import AnalyzeRequest, AnalyzeResponse
from app.services.orchestrator import orchestrator
from app.core.exceptions import OrchestrationError, http_error

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/analyze", response_model=AnalyzeResponse)
async def analyze(request: AnalyzeRequest) -> AnalyzeResponse:
    """
    Run the 4-agent LifeSphere AI pipeline on a user's life situation.

    The endpoint:
    1. Validates the request
    2. Runs Context Analyzer → Planner → Wellness Advisor → Moderator
    3. Saves everything to Firestore
    4. Returns the complete structured analysis

    Takes approximately 15-30 seconds depending on Gemini response times.
    """
    logger.info(
        f"POST /api/analyze | user={request.user_id or 'anon'} | "
        f"prompt_length={len(request.prompt)}"
    )

    # Basic prompt sanity check (Pydantic handles length, this catches empty strings)
    if not request.prompt.strip():
        raise http_error(400, "Prompt cannot be empty or whitespace only")

    try:
        result = orchestrator.run(
            prompt=request.prompt,
            user_id=request.user_id,
            user_name=request.user_name,
        )
        return result

    except OrchestrationError as e:
        logger.error(f"Orchestration error: {e}")
        raise http_error(500, f"Analysis pipeline failed: {str(e)}")

    except Exception as e:
        logger.error(f"Unexpected error in /api/analyze: {e}", exc_info=True)
        raise http_error(500, "An unexpected error occurred. Please try again.")


@router.post("/analyze/stream")
async def analyze_stream(request: AnalyzeRequest):
    """
    BONUS ENDPOINT: Streaming version using Server-Sent Events.

    The frontend can connect to this endpoint and receive real-time progress
    updates as each agent completes, then the final full response at the end.

    Frontend usage:
        const es = new EventSource('/api/analyze/stream');
        es.onmessage = (e) => {
            const data = JSON.parse(e.data);
            if (data.type === 'progress') updateProgress(data);
            if (data.type === 'complete') showResults(data.result);
        };
    """
    progress_events = []
    final_result = None
    error_message = None

    def on_progress(step: int, agent: str, status: str, message: str):
        """Collect progress events to stream."""
        progress_events.append({
            "type": "progress",
            "step": step,
            "total_steps": 4,
            "agent_name": agent,
            "status": status,
            "message": message,
        })

    async def event_generator() -> AsyncGenerator[str, None]:
        nonlocal final_result, error_message

        # Send initial connection event
        yield f"data: {json.dumps({'type': 'connected', 'message': 'Pipeline starting...'})}\n\n"

        try:
            # Run orchestration in a way that lets us stream progress
            # We use a simple approach: run synchronously but the progress callback
            # will populate progress_events that we yield as we go
            import asyncio
            import concurrent.futures

            loop = asyncio.get_event_loop()

            with concurrent.futures.ThreadPoolExecutor() as pool:
                # Run orchestrator in thread pool to not block async loop
                future = loop.run_in_executor(
                    pool,
                    lambda: orchestrator.run(
                        prompt=request.prompt,
                        user_id=request.user_id,
                        user_name=request.user_name,
                        on_progress=on_progress,
                    )
                )

                # While orchestrator runs, yield progress events as they arrive
                last_sent_index = 0
                while not future.done():
                    await asyncio.sleep(0.3)  # Poll every 300ms
                    while last_sent_index < len(progress_events):
                        event = progress_events[last_sent_index]
                        yield f"data: {json.dumps(event)}\n\n"
                        last_sent_index += 1

                # Drain any remaining events
                while last_sent_index < len(progress_events):
                    event = progress_events[last_sent_index]
                    yield f"data: {json.dumps(event)}\n\n"
                    last_sent_index += 1

                final_result = await future

            # Send the complete result
            yield f"data: {json.dumps({'type': 'complete', 'result': final_result.model_dump(mode='json')})}\n\n"

        except OrchestrationError as e:
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"
        except Exception as e:
            logger.error(f"Streaming error: {e}", exc_info=True)
            yield f"data: {json.dumps({'type': 'error', 'message': 'Pipeline failed unexpectedly'})}\n\n"
        finally:
            yield f"data: {json.dumps({'type': 'done'})}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",  # Disable Nginx buffering
        },
    )
