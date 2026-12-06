"""Shared cache for approved public reels with strict private-upload isolation."""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path

from ..schemas.pipeline import PaperExtraction

_ARXIV_RE = re.compile(r"(?:arXiv\s*[:_ -]?\s*)?(\d{4}\.\d{4,5})(v\d+)?", re.IGNORECASE)
_DOI_RE = re.compile(r"\b(10\.\d{4,9}/[-._;()/:A-Za-z0-9]+)\b")


@dataclass(frozen=True)
class CacheKey:
    paper_identifier: str
    paper_version: str
    content_sha256: str
    language: str
    duration_s: int
    pipeline_version: str
    model_name: str
    schema_version: int = 1
    storyboard_schema_version: str = "storyboard.2"
    animation_schema_version: str = "reel.v1"
    verification_policy_version: str = "scientific.2"

    def identity(self, *, include_content_hash: bool = True) -> dict[str, object]:
        value: dict[str, object] = {
            "paper_identifier": self.paper_identifier,
            "paper_version": self.paper_version,
            "language": self.language,
            "duration_s": self.duration_s,
            "pipeline_version": self.pipeline_version,
            "model_name": self.model_name,
            "schema_version": self.schema_version,
            "storyboard_schema_version": self.storyboard_schema_version,
            "animation_schema_version": self.animation_schema_version,
            "verification_policy_version": self.verification_policy_version,
        }
        if include_content_hash:
            value["content_sha256"] = self.content_sha256
        return value

    def digest(self) -> str:
        raw = json.dumps(self.identity(), sort_keys=True)
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]

    def canonical_digest(self) -> str:
        """Identity excluding raw PDF bytes hash, for duplicate-paper detection across re-uploads."""
        raw = json.dumps(self.identity(include_content_hash=False), sort_keys=True)
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]


def build_cache_key(
    extraction: PaperExtraction,
    *,
    duration_s: int,
    pipeline_version: str,
    model_name: str,
    language: str = "en",
    storyboard_schema_version: str = "storyboard.2",
    animation_schema_version: str = "reel.v1",
    verification_policy_version: str = "scientific.2",
) -> CacheKey:
    head = " ".join(p.text for p in extraction.pages[:2])
    paper_id = extraction.sha256[:16]
    version = "v1"

    arxiv = _ARXIV_RE.search(head) or _ARXIV_RE.search(extraction.filename)
    if arxiv:
        paper_id = f"arxiv:{arxiv.group(1)}"
        version = arxiv.group(2) or "v1"
    else:
        doi = _DOI_RE.search(head)
        if doi:
            paper_id = f"doi:{doi.group(1).lower()}"

    return CacheKey(
        paper_identifier=paper_id,
        paper_version=version,
        content_sha256=extraction.sha256,
        language=language,
        duration_s=duration_s,
        pipeline_version=pipeline_version,
        model_name=model_name,
        schema_version=1,
        storyboard_schema_version=storyboard_schema_version,
        animation_schema_version=animation_schema_version,
        verification_policy_version=verification_policy_version,
    )


class PublicReelCache:
    """Reusable disk cache for approved_public reels only."""

    def __init__(self, cache_dir: Path) -> None:
        self._dir = cache_dir
        self._dir.mkdir(parents=True, exist_ok=True)

    def count_entries(self) -> int:
        return sum(1 for _ in self._dir.glob("*.json"))

    def get(
        self,
        key: CacheKey,
        *,
        visibility: str,
    ) -> dict[str, object] | None:
        if visibility != "approved_public":
            return None
        candidates = [self._dir / f"{key.digest()}.json"]
        if key.paper_identifier.startswith(("arxiv:", "doi:")):
            candidates.append(self._dir / f"canon_{key.canonical_digest()}.json")
        path = next((p for p in candidates if p.is_file()), None)
        if path is None:
            return None
        try:
            cached = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return None
        if not isinstance(cached, dict):
            return None
        expected_identity = key.identity(
            include_content_hash=not path.name.startswith("canon_")
        )
        cached_identity = cached.get("cache_identity")
        if not isinstance(cached_identity, dict):
            return None
        if path.name.startswith("canon_"):
            cached_identity = {
                k: v for k, v in cached_identity.items() if k != "content_sha256"
            }
        if cached_identity != expected_identity:
            return None
        if cached.get("review_status") not in {"machine_validated", "human_reviewed"}:
            return None
        required = ("research_analysis.json", "evidence.json", "storyboard.json", "reel.json")
        if any(not isinstance(cached.get(name), str) for name in required):
            return None
        try:
            reel = json.loads(str(cached["reel.json"]))
        except json.JSONDecodeError:
            return None
        if not isinstance(reel, dict) or reel.get("schema_version") != 1:
            return None
        return cached

    def put(
        self,
        key: CacheKey,
        *,
        visibility: str,
        artifacts: dict[str, object],
    ) -> bool:
        """Store artifacts only if explicitly marked approved_public."""
        if visibility != "approved_public":
            return False
        path = self._dir / f"{key.digest()}.json"
        payload = json.dumps(
            {**artifacts, "cache_identity": key.identity()},
            indent=2,
        )
        temporary = path.with_suffix(".tmp")
        temporary.write_text(payload, encoding="utf-8")
        temporary.replace(path)
        if key.paper_identifier.startswith(("arxiv:", "doi:")):
            canon_path = self._dir / f"canon_{key.canonical_digest()}.json"
            canon_tmp = canon_path.with_suffix(".tmp")
            canon_tmp.write_text(payload, encoding="utf-8")
            canon_tmp.replace(canon_path)
        return True
