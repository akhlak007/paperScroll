"""Optional disk-backed queue for jobs deferred due to free-quota exhaustion."""

from __future__ import annotations

import json
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class DeferredJobItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    job_id: str = Field(min_length=1, max_length=64)
    paper_id: str = Field(min_length=1, max_length=64)
    duration_s: Literal[30, 60]
    provider_name: Literal["ollama", "gemini", "mock"]
    document_visibility: Literal["private", "approved_public"]
    cloud_consent: bool = False
    reason: str = Field(max_length=240)
    queued_at_utc: str
    status: Literal["waiting_for_quota", "dispatched", "cancelled"] = "waiting_for_quota"


class PersistentDeferredQueue:
    """Stores deferred job metadata (never secrets or full PDFs) across restarts."""

    def __init__(self, queue_path: Path, *, max_items: int = 50) -> None:
        self._path = queue_path
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._max_items = max_items
        self._lock = threading.Lock()
        self._items: list[DeferredJobItem] = self._load()

    def _load(self) -> list[DeferredJobItem]:
        if not self._path.is_file():
            return []
        try:
            raw = json.loads(self._path.read_text(encoding="utf-8"))
            if isinstance(raw, list):
                return [DeferredJobItem.model_validate(item) for item in raw]
        except (OSError, ValueError):
            pass
        return []

    def _save(self) -> None:
        payload = [item.model_dump() for item in self._items]
        self._path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def enqueue(
        self,
        *,
        job_id: str,
        paper_id: str,
        duration_s: Literal[30, 60],
        provider_name: Literal["ollama", "gemini", "mock"],
        document_visibility: Literal["private", "approved_public"],
        cloud_consent: bool,
        reason: str,
    ) -> DeferredJobItem:
        with self._lock:
            self._items = [i for i in self._items if i.job_id != job_id]
            if len(self._items) >= self._max_items:
                # Drop oldest terminal item first, otherwise reject
                active = [i for i in self._items if i.status == "waiting_for_quota"]
                if len(active) >= self._max_items:
                    raise ValueError("Deferred generation queue is full.")
                self._items = active
            item = DeferredJobItem(
                job_id=job_id,
                paper_id=paper_id,
                duration_s=duration_s,
                provider_name=provider_name,
                document_visibility=document_visibility,
                cloud_consent=cloud_consent,
                reason=reason[:240],
                queued_at_utc=datetime.now(timezone.utc).isoformat(),
                status="waiting_for_quota",
            )
            self._items.append(item)
            self._save()
            return item

    def list_items(self, *, only_waiting: bool = False) -> list[DeferredJobItem]:
        with self._lock:
            if only_waiting:
                return [i for i in self._items if i.status == "waiting_for_quota"]
            return list(self._items)

    def get(self, job_id: str) -> DeferredJobItem | None:
        with self._lock:
            return next((i for i in self._items if i.job_id == job_id), None)

    def mark_status(
        self,
        job_id: str,
        status: Literal["waiting_for_quota", "dispatched", "cancelled"],
    ) -> bool:
        with self._lock:
            for idx, item in enumerate(self._items):
                if item.job_id == job_id:
                    self._items[idx] = item.model_copy(update={"status": status})
                    self._save()
                    return True
        return False

    def remove(self, job_id: str) -> bool:
        with self._lock:
            before = len(self._items)
            self._items = [i for i in self._items if i.job_id != job_id]
            if len(self._items) != before:
                self._save()
                return True
        return False
