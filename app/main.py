"""
Swift Triage Body Mapper — FastAPI microservice.

Translates 2D SVG body-part interactions into clinical starting points
for the Triage Engine.

Endpoints
---------
POST /map-injury            Map an SVG body part to a triage session.
GET  /metadata/body-parts   List all valid SVG IDs the frontend should support.
GET  /health                Liveness probe.
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .mapping import (
    BODY_PART_REGISTRY,
    DEFAULT_CHIEF_COMPLAINT,
    DEFAULT_LABEL,
    lookup,
)
from .models import (
    BodyPartMetadata,
    BodyPartsListResponse,
    MapInjuryRequest,
    MapInjuryResponse,
    TriageQuestionResponse,
)
from .triage_client import bootstrap_session, close_client

# ── Logging ──────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(name)s  %(message)s",
)
logger = logging.getLogger(__name__)


# ── Lifespan ─────────────────────────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("🗺️  Swift Triage Body Mapper starting up …")
    yield
    logger.info("🛑 Shutting down — closing httpx client")
    await close_client()


# ── App ──────────────────────────────────────────────────────────────────────
app = FastAPI(
    title="Swift Triage Body Mapper",
    description=(
        "Translates 2D SVG body-part interactions into clinical triage "
        "starting points by orchestrating the Triage Engine."
    ),
    version=settings.service_version,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Routes ───────────────────────────────────────────────────────────────────


@app.get("/health", tags=["ops"])
async def health():
    """Liveness probe."""
    return {
        "status": "ok",
        "service": settings.service_name,
        "version": settings.service_version,
    }


@app.post(
    "/map-injury",
    response_model=MapInjuryResponse,
    tags=["triage"],
    summary="Map an SVG body-part tap to a triage session",
)
async def map_injury(req: MapInjuryRequest):
    """
    Accept a ``body_part_id`` from the frontend body diagram and:

    1. Look up the corresponding chief complaint.
    2. Bootstrap a Triage Engine session (auto-fill demographics).
    3. Inject the chief complaint.
    4. Return the first clinical question from the triage branch.

    If the ``body_part_id`` is unknown, falls back to a **General Assessment**
    pathway.
    """
    entry = lookup(req.body_part_id)

    if entry is not None:
        chief = entry.chief_complaint
        label = entry.label
        logger.info(
            "Mapped body_part_id=%s → %s (%s)",
            req.body_part_id,
            chief,
            label,
        )
    else:
        # Unknown SVG ID → fall back to general assessment
        chief = DEFAULT_CHIEF_COMPLAINT
        label = DEFAULT_LABEL
        logger.warning(
            "Unknown body_part_id=%s — falling back to %s",
            req.body_part_id,
            chief,
        )

    # Orchestrate multi-step Triage Engine bootstrap
    try:
        first_question = await bootstrap_session(
            session_id=req.session_id,
            chief_complaint=chief,
            sex=settings.default_sex,
            age_group=settings.default_age_group,
        )
    except httpx.HTTPStatusError as exc:
        logger.error(
            "Triage Engine returned %s: %s",
            exc.response.status_code,
            exc.response.text,
        )
        raise HTTPException(
            status_code=502,
            detail=(
                f"Triage Engine error: {exc.response.status_code} — "
                f"{exc.response.text}"
            ),
        ) from exc
    except httpx.ConnectError as exc:
        logger.error("Cannot reach Triage Engine: %s", exc)
        raise HTTPException(
            status_code=503,
            detail="Triage Engine is unreachable. Is it running?",
        ) from exc

    return MapInjuryResponse(
        session_id=req.session_id,
        body_part_id=req.body_part_id,
        chief_complaint=chief,
        first_question=first_question,
    )


@app.get(
    "/metadata/body-parts",
    response_model=BodyPartsListResponse,
    tags=["metadata"],
    summary="List all valid SVG body-part IDs",
)
async def list_body_parts():
    """
    Return every SVG ID the frontend body diagram should support.

    The frontend can use this to dynamically highlight interactive regions
    and stay in sync with the backend mapping.
    """
    parts = [
        BodyPartMetadata(
            svg_id=e.svg_id,
            label=e.label,
            chief_complaint=e.chief_complaint,
            zone=e.zone,
        )
        for e in BODY_PART_REGISTRY
    ]
    return BodyPartsListResponse(count=len(parts), body_parts=parts)
