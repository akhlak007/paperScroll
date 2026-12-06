"""Deterministic compiler from validated Storyboard to canonical reel.v1 JSON."""

from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

import jsonschema

from ..config import settings
from ..schemas.pipeline import EvidenceBundle
from ..schemas.storyboard import ALLOWED_COMPONENTS, ComponentParams, Storyboard, StoryboardScene

_COLOR_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")


class ReelCompilationError(ValueError):
    """Raised when storyboard compilation or reel.v1 schema validation fails."""


@lru_cache(maxsize=1)
def _load_canonical_schema() -> dict[str, object]:
    with Path(settings.canonical_schema_path).open("r", encoding="utf-8") as fh:
        return json.load(fh)


def _sanitize_params(component: str, raw: ComponentParams) -> dict[str, object]:
    """Copy already validated scientific parameters without inventing defaults."""
    if component not in ALLOWED_COMPONENTS:
        raise ReelCompilationError(f"Unsupported component '{component}'.")
    clean = raw.model_dump(exclude_none=True)
    if not clean:
        raise ReelCompilationError(
            f"Component '{component}' requires scientifically meaningful parameters."
        )
    return clean


def _allocate_scene_windows(scenes: list[StoryboardScene], duration_ms: int) -> list[tuple[int, int]]:
    shares = [s.duration_share for s in scenes]
    total_share = sum(shares) or 1.0
    windows: list[tuple[int, int]] = []
    cursor = 0
    for idx, share in enumerate(shares):
        if idx == len(shares) - 1:
            end = duration_ms
        else:
            span = max(1000, int(round((share / total_share) * duration_ms)))
            remaining_min = (len(shares) - 1 - idx) * 1000
            end = min(duration_ms - remaining_min, cursor + span)
        windows.append((cursor, end))
        cursor = end
    return windows


def compile_storyboard_to_reel(
    storyboard: Storyboard,
    evidence: EvidenceBundle,
    *,
    fixture_label: str = "AI Generated Draft",
) -> dict[str, object]:
    """Compile a validated Storyboard + EvidenceBundle into a reel.v1 dictionary."""
    valid_claim_ids = {c.id for c in evidence.claims if c.status != "rejected"}
    claims_json = [
        {
            "id": c.id,
            "text": c.text[:240],
            "page": c.page,
            "section": c.section[:80],
            "quote": c.quote[:360],
        }
        for c in evidence.claims
        if c.status != "rejected"
    ]

    windows = _allocate_scene_windows(storyboard.scenes, storyboard.duration_ms)
    compiled_scenes: list[dict[str, object]] = []
    captions: list[dict[str, object]] = []

    for idx, (scene, (start_ms, end_ms)) in enumerate(zip(storyboard.scenes, windows)):
        if scene.component not in ALLOWED_COMPONENTS:
            raise ReelCompilationError(f"Unknown component '{scene.component}'.")

        accent = scene.accent_color if _COLOR_RE.match(scene.accent_color) else "#16A89E"
        scene_claims = [cid for cid in scene.claim_ids if cid in valid_claim_ids]
        params = _sanitize_params(scene.component, scene.component_params)

        bg_id = f"{scene.id}_panel"
        badge_id = f"{scene.id}_tag"
        title_id = f"{scene.id}_title"
        comp_id = f"{scene.id}_comp"
        foot_id = f"{scene.id}_foot"
        group_id = f"{scene.id}_group"

        badge_text = "ILLUSTRATIVE" if scene.is_illustrative else scene.purpose.upper()
        foot_text = (
            "Illustrative diagram — see evidence"
            if scene.is_illustrative
            else (f"Evidence: {', '.join(scene_claims)}" if scene_claims else "Paper-derived structure")
        )

        # Reserve header (y < 0.22) and caption safe zones (handled by ReelPlayer)
        objects: list[dict[str, object]] = [
            {
                "id": group_id,
                "type": "group",
                "x": 0.06,
                "y": 0.22,
                "width": 0.88,
                "height": 0.68,
                "color": "#132029",
                "layer": 0,
                "clip": True,
            },
            {
                "id": bg_id,
                "type": "rect",
                "parent_id": group_id,
                "x": 0.0,
                "y": 0.0,
                "width": 1.0,
                "height": 1.0,
                "corner_radius": 0.035,
                "color": "#132029",
                "opacity": 0.92,
                "layer": 1,
            },
            {
                "id": badge_id,
                "type": "text",
                "parent_id": group_id,
                "x": 0.06,
                "y": 0.07,
                "text": badge_text[:32],
                "font_size": 0.026,
                "max_width": 0.45,
                "color": "#F59E0B" if scene.is_illustrative else accent,
                "layer": 3,
            },
            {
                "id": title_id,
                "type": "text",
                "parent_id": group_id,
                "x": 0.06,
                "y": 0.14,
                "text": scene.title[:48],
                "font_size": 0.042,
                "max_width": 0.88,
                "color": "#F5F7F8",
                "layer": 3,
            },
            {
                "id": comp_id,
                "type": "component",
                "parent_id": group_id,
                "x": 0.06,
                "y": 0.24,
                "width": 0.88,
                "height": 0.62,
                "color": accent,
                "component": scene.component,
                "params": params,
                "layer": 2,
            },
            {
                "id": foot_id,
                "type": "text",
                "parent_id": group_id,
                "x": 0.06,
                "y": 0.91,
                "text": foot_text[:64],
                "font_size": 0.024,
                "max_width": 0.88,
                "color": "#94A3B8",
                "layer": 3,
            },
        ]

        mid_ms = start_ms + max(250, (end_ms - start_ms) // 2)
        tracks: list[dict[str, object]] = [
            {
                "target": comp_id,
                "property": "highlight",
                "easing": "easeInOut",
                "keys": [
                    {"t_ms": start_ms, "value": 0.15},
                    {"t_ms": mid_ms, "value": 0.95},
                    {"t_ms": end_ms, "value": 0.45},
                ],
            },
            {
                "target": group_id,
                "property": "opacity",
                "easing": "easeOut",
                "keys": [
                    {"t_ms": start_ms, "value": 0.25 if idx > 0 else 0.75},
                    {"t_ms": min(end_ms, start_ms + 350), "value": 1.0},
                ],
            },
        ]

        if scene.motion_focus == "draw":
            tracks.append(
                {
                    "target": comp_id,
                    "property": "draw_progress",
                    "easing": "easeInOut",
                    "keys": [
                        {"t_ms": start_ms, "value": 0.0},
                        {"t_ms": end_ms, "value": 1.0},
                    ],
                }
            )

        if scene.motion_focus == "zoom_in":
            tracks.append(
                {
                    "target": "@camera",
                    "property": "camera_zoom",
                    "easing": "easeInOut",
                    "keys": [
                        {"t_ms": start_ms, "value": 1.0},
                        {"t_ms": end_ms, "value": 1.12},
                    ],
                }
            )
        elif scene.motion_focus == "pan_right":
            tracks.append(
                {
                    "target": "@camera",
                    "property": "camera_x",
                    "easing": "easeInOut",
                    "keys": [
                        {"t_ms": start_ms, "value": -0.02},
                        {"t_ms": end_ms, "value": 0.02},
                    ],
                }
            )

        compiled_scenes.append(
            {
                "id": scene.id,
                "start_ms": start_ms,
                "end_ms": end_ms,
                "narration": scene.narration[:280],
                "transition": scene.transition,
                "claim_ids": scene_claims,
                "objects": objects,
                "tracks": tracks,
            }
        )
        captions.append(
            {
                "start_ms": start_ms,
                "end_ms": end_ms,
                "text": scene.caption[:220],
            }
        )

    reel: dict[str, object] = {
        "schema_version": 1,
        "paper_id": storyboard.paper_id[:64],
        "title": storyboard.title[:120],
        "subtitle": storyboard.subtitle[:120],
        "duration_ms": storyboard.duration_ms,
        "language": "en",
        "fixture_label": fixture_label[:48],
        "claims": claims_json,
        "scenes": compiled_scenes,
        "captions": captions,
    }

    try:
        jsonschema.validate(instance=reel, schema=_load_canonical_schema())
    except jsonschema.ValidationError as exc:
        raise ReelCompilationError(f"Canonical reel.v1 schema error: {exc.message}") from exc

    return reel
