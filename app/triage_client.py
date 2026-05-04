"""
Async HTTP client for the Triage Engine.

Orchestrates a multi-step session bootstrap:
  1. POST /next-question with last_answer=null  → "What is the patient's sex?"
  2. POST /next-question with last_answer=sex   → "What is the patient's age group?"
  3. POST /next-question with last_answer=age   → "What is the chief complaint?"
  4. POST /next-question with last_answer=chief → first clinical question

The body mapper injects default demographics (male / adult) and the mapped
chief complaint so the frontend receives the first *real* clinical question.
"""

from __future__ import annotations

import logging
from typing import Any

import httpx

from .config import settings
from .models import TriageQuestionResponse

logger = logging.getLogger(__name__)

# Reusable async client (created at module level for connection pooling)
_client: httpx.AsyncClient | None = None


async def _get_client() -> httpx.AsyncClient:
    """Lazily create / return the shared httpx client."""
    global _client
    if _client is None or _client.is_closed:
        _client = httpx.AsyncClient(
            base_url=settings.triage_engine_url,
            timeout=httpx.Timeout(10.0, connect=5.0),
        )
    return _client


async def close_client() -> None:
    """Gracefully close the httpx client (called on shutdown)."""
    global _client
    if _client is not None and not _client.is_closed:
        await _client.aclose()
        _client = None


async def _post_next_question(
    client: httpx.AsyncClient,
    session_id: str,
    last_answer: str | None,
) -> dict[str, Any]:
    """Fire a single /next-question call and return the JSON response."""
    payload = {"session_id": session_id, "last_answer": last_answer}
    resp = await client.post("/next-question", json=payload)
    resp.raise_for_status()
    return resp.json()


async def bootstrap_session(
    session_id: str,
    chief_complaint: str,
    *,
    sex: str = settings.default_sex,
    age_group: str = settings.default_age_group,
) -> TriageQuestionResponse:
    """
    Bootstrap a Triage Engine session and inject a chief complaint.

    Automates the demographic preamble so that the caller receives the
    first *clinical* question for the mapped body part.

    Returns
    -------
    TriageQuestionResponse
        The first clinical question from the appropriate triage branch.

    Raises
    ------
    httpx.HTTPStatusError
        If any call to the Triage Engine fails.
    """
    client = await _get_client()

    # Step 1: start session → asks for sex
    logger.info("▶ Starting triage session %s", session_id)
    await _post_next_question(client, session_id, None)

    # Step 2: answer sex → asks for age group
    logger.info("  ↳ Injecting sex=%s", sex)
    await _post_next_question(client, session_id, sex)

    # Step 3: answer age group → asks for chief complaint
    logger.info("  ↳ Injecting age_group=%s", age_group)
    await _post_next_question(client, session_id, age_group)

    # Step 4: answer chief complaint → first clinical question
    logger.info("  ↳ Injecting chief_complaint=%s", chief_complaint)
    result = await _post_next_question(client, session_id, chief_complaint)

    logger.info(
        "✅ Session %s bootstrapped → branch=%s",
        session_id,
        result.get("current_branch"),
    )

    return TriageQuestionResponse(**result)
