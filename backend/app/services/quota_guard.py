"""Daily cloud quota management, per-client abuse prevention, and request budgeting."""

from __future__ import annotations

import json
import threading
import time
from datetime import datetime, timezone
from pathlib import Path


def _utc_today() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


class CloudQuotaGuard:
    """Persistent daily cloud request budget and per-client rate/abuse guard.

    Prevents runaway free-tier consumption, enforces per-client daily caps,
    and respects HTTP 429 cooldowns without any paid fallback.
    """

    def __init__(
        self,
        ledger_path: Path,
        *,
        daily_request_limit: int = 40,
        per_client_daily_limit: int = 16,
        max_requests_per_job: int = 4,
        cooldown_seconds: int = 300,
    ) -> None:
        self._path = ledger_path
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._daily_limit = max(1, daily_request_limit)
        self._per_client_limit = max(1, per_client_daily_limit)
        self._max_per_job = max(1, max_requests_per_job)
        self._cooldown_s = max(1, cooldown_seconds)
        self._lock = threading.Lock()
        self._state = self._load_or_reset()

    def _default_state(self) -> dict[str, object]:
        return {
            "date_utc": _utc_today(),
            "global_requests_used": 0,
            "per_client_requests": {},
            "cooldown_until_epoch": 0.0,
        }

    def _load_or_reset(self) -> dict[str, object]:
        today = _utc_today()
        if self._path.is_file():
            try:
                data = json.loads(self._path.read_text(encoding="utf-8"))
                if isinstance(data, dict) and data.get("date_utc") == today:
                    return {
                        "date_utc": today,
                        "global_requests_used": int(data.get("global_requests_used", 0) or 0),
                        "per_client_requests": dict(data.get("per_client_requests") or {}),
                        "cooldown_until_epoch": float(data.get("cooldown_until_epoch", 0.0) or 0.0),
                    }
            except (OSError, ValueError, TypeError):
                pass
        return self._default_state()

    def _rollover_if_needed(self) -> None:
        today = _utc_today()
        if self._state.get("date_utc") != today:
            self._state = self._default_state()
            self._save()

    def _save(self) -> None:
        self._path.write_text(json.dumps(self._state, indent=2), encoding="utf-8")

    def check_admission(
        self,
        client_id: str,
        *,
        estimated_requests: int = 2,
    ) -> tuple[bool, str | None, str | None]:
        """Check whether a cloud job may proceed under daily, per-client, and 429 budgets."""
        safe_client = (client_id or "local-default")[:64]
        with self._lock:
            self._rollover_if_needed()
            now = time.time()
            cooldown_until = float(self._state.get("cooldown_until_epoch", 0.0) or 0.0)
            if now < cooldown_until:
                wait_s = int(cooldown_until - now) + 1
                return (
                    False,
                    "quota_exhausted",
                    f"Free-tier cloud cooldown active after HTTP 429 ({wait_s}s remaining). "
                    "No paid fallback is enabled; view cached reels or retry later.",
                )

            global_used = int(self._state.get("global_requests_used", 0) or 0)
            if global_used + estimated_requests > self._daily_limit:
                return (
                    False,
                    "quota_exhausted",
                    f"Daily free-tier cloud request budget reached ({global_used}/{self._daily_limit}). "
                    "No paid fallback is enabled; cached reels remain available.",
                )

            per_client = self._state.get("per_client_requests") or {}
            client_used = int(per_client.get(safe_client, 0) or 0)
            if client_used + estimated_requests > self._per_client_limit:
                return (
                    False,
                    "client_quota_exceeded",
                    f"Per-client daily cloud limit reached ({client_used}/{self._per_client_limit}). "
                    "Use local mode, view cached reels, or retry tomorrow.",
                )
            return True, None, None

    def record_requests(self, client_id: str, count: int) -> None:
        if count <= 0:
            return
        safe_client = (client_id or "local-default")[:64]
        with self._lock:
            self._rollover_if_needed()
            self._state["global_requests_used"] = (
                int(self._state.get("global_requests_used", 0) or 0) + count
            )
            per_client = dict(self._state.get("per_client_requests") or {})
            per_client[safe_client] = int(per_client.get(safe_client, 0) or 0) + count
            self._state["per_client_requests"] = per_client
            self._save()

    def record_429_cooldown(self) -> None:
        with self._lock:
            self._rollover_if_needed()
            self._state["cooldown_until_epoch"] = time.time() + self._cooldown_s
            self._save()

    def status(self) -> dict[str, object]:
        with self._lock:
            self._rollover_if_needed()
            used = int(self._state.get("global_requests_used", 0) or 0)
            cooldown_until = float(self._state.get("cooldown_until_epoch", 0.0) or 0.0)
            return {
                "date_utc": self._state.get("date_utc"),
                "daily_request_limit": self._daily_limit,
                "daily_requests_used": used,
                "daily_requests_remaining": max(0, self._daily_limit - used),
                "per_client_daily_limit": self._per_client_limit,
                "max_requests_per_job": self._max_per_job,
                "cooldown_active": time.time() < cooldown_until,
            }
