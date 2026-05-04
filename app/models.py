"""
Pydantic schemas for the Swift Triage Body Mapper service.
"""

from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field


# ── Requests ─────────────────────────────────────────────────────────────────

class MapInjuryRequest(BaseModel):
    """Payload for the POST /map-injury endpoint."""

    body_part_id: str = Field(
        ...,
        description="SVG element ID representing the tapped body region.",
        examples=["chest_front", "head_top"],
    )
    session_id: str = Field(
        ...,
        description="Unique session identifier shared with the Triage Engine.",
        examples=["sess-abc-123"],
    )


# ── Responses ────────────────────────────────────────────────────────────────

class TriageQuestionResponse(BaseModel):
    """Proxied first-question payload returned by the Triage Engine."""

    session_id: str
    question: str
    expected_input: str
    current_branch: str
    is_final: bool = False
    final_status: Optional[str] = None
    options: Optional[list[str]] = None
    progress: Optional[float] = None


class MapInjuryResponse(BaseModel):
    """Full response from /map-injury."""

    session_id: str
    body_part_id: str
    chief_complaint: str
    first_question: TriageQuestionResponse


class BodyPartMetadata(BaseModel):
    """Metadata about a single SVG body-part region."""

    svg_id: str = Field(..., description="SVG element ID")
    label: str = Field(..., description="Human-readable label")
    chief_complaint: str = Field(
        ..., description="Mapped chief complaint for the Triage Engine"
    )
    zone: str = Field(
        ..., description="Anatomical zone grouping (e.g. 'head', 'torso')"
    )


class BodyPartsListResponse(BaseModel):
    """Response from /metadata/body-parts."""

    count: int
    body_parts: list[BodyPartMetadata]
