"""
SVG body-part ID → Chief Complaint mapping registry.

Each entry maps an SVG element ID (used on the frontend body diagram)
to the exact chief-complaint string expected by the Triage Engine's
decision tree at the `chief_complaint` node.

The Triage Engine accepts:
  chest_pain | respiratory | injury | abdominal | neurological | fever
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class BodyPartEntry:
    """Describes a single mappable body region."""

    svg_id: str
    label: str
    chief_complaint: str
    zone: str


# ── Master registry ──────────────────────────────────────────────────────────

BODY_PART_REGISTRY: list[BodyPartEntry] = [
    # ── Head & Neck ──────────────────────────────────────────────────────
    BodyPartEntry("head_top", "Top of Head", "neurological", "head"),
    BodyPartEntry("head_front", "Face / Forehead", "neurological", "head"),
    BodyPartEntry("head_back", "Back of Head", "neurological", "head"),
    BodyPartEntry("neck_front", "Throat / Neck (front)", "respiratory", "head"),
    BodyPartEntry("neck_back", "Neck (back)", "injury", "head"),

    # ── Torso — Front ────────────────────────────────────────────────────
    BodyPartEntry("chest_front", "Chest (front)", "chest_pain", "torso"),
    BodyPartEntry("chest_left", "Left Chest", "chest_pain", "torso"),
    BodyPartEntry("chest_right", "Right Chest", "chest_pain", "torso"),
    BodyPartEntry("stomach_upper", "Upper Abdomen", "abdominal", "torso"),
    BodyPartEntry("stomach_lower", "Lower Abdomen", "abdominal", "torso"),
    BodyPartEntry("pelvis_front", "Pelvis (front)", "abdominal", "torso"),

    # ── Torso — Back ─────────────────────────────────────────────────────
    BodyPartEntry("back_upper", "Upper Back", "injury", "torso"),
    BodyPartEntry("back_lower", "Lower Back", "injury", "torso"),

    # ── Arms ─────────────────────────────────────────────────────────────
    BodyPartEntry("shoulder_left", "Left Shoulder", "injury", "arm"),
    BodyPartEntry("shoulder_right", "Right Shoulder", "injury", "arm"),
    BodyPartEntry("arm_left", "Left Arm", "injury", "arm"),
    BodyPartEntry("arm_right", "Right Arm", "injury", "arm"),
    BodyPartEntry("elbow_left", "Left Elbow", "injury", "arm"),
    BodyPartEntry("elbow_right", "Right Elbow", "injury", "arm"),
    BodyPartEntry("forearm_left", "Left Forearm", "injury", "arm"),
    BodyPartEntry("forearm_right", "Right Forearm", "injury", "arm"),
    BodyPartEntry("hand_left", "Left Hand", "injury", "arm"),
    BodyPartEntry("hand_right", "Right Hand", "injury", "arm"),

    # ── Legs ─────────────────────────────────────────────────────────────
    BodyPartEntry("thigh_left", "Left Thigh", "injury", "leg"),
    BodyPartEntry("thigh_right", "Right Thigh", "injury", "leg"),
    BodyPartEntry("knee_left", "Left Knee", "injury", "leg"),
    BodyPartEntry("knee_right", "Right Knee", "injury", "leg"),
    BodyPartEntry("shin_left", "Left Shin", "injury", "leg"),
    BodyPartEntry("shin_right", "Right Shin", "injury", "leg"),
    BodyPartEntry("foot_left", "Left Foot", "injury", "leg"),
    BodyPartEntry("foot_right", "Right Foot", "injury", "leg"),
]

# ── Lookup helpers ───────────────────────────────────────────────────────────

_SVG_ID_MAP: dict[str, BodyPartEntry] = {
    entry.svg_id: entry for entry in BODY_PART_REGISTRY
}

# Default complaint when the SVG ID is not recognised
DEFAULT_CHIEF_COMPLAINT = "chest_pain"
DEFAULT_LABEL = "General Assessment"


def lookup(svg_id: str) -> BodyPartEntry | None:
    """Return the registry entry for *svg_id*, or ``None``."""
    return _SVG_ID_MAP.get(svg_id)


def all_svg_ids() -> list[str]:
    """Return every supported SVG ID."""
    return list(_SVG_ID_MAP.keys())
