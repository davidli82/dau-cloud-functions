from __future__ import annotations
from collections import defaultdict
from dataclasses import asdict
from datetime import datetime, timezone
from threading import Lock
from typing import Any, Dict, List, Optional, Set

from .types import ActivityEvent

class InMemoryActivityStore:
    """Thread-safe in-memory store optimized for DAU queries.

    Data layout:
      - users_by_date[YYYY-MM-DD] -> set(user_id)   (fast unique count)
      - events_by_date[YYYY-MM-DD] -> list[ActivityEvent] (retrieve logs)
    """

    def __init__(self) -> None:
        self._users_by_date: Dict[str, Set[str]] = defaultdict(set)
        self._events_by_date: Dict[str, List[ActivityEvent]] = defaultdict(list)
        self._lock = Lock()

    @staticmethod
    def _date_key(dt_utc: datetime) -> str:
        # dt_utc is expected to be timezone-aware UTC
        return dt_utc.date().isoformat()

    def log(self, event: ActivityEvent) -> None:
        date_key = self._date_key(event.timestamp.astimezone(timezone.utc))
        with self._lock:
            self._users_by_date[date_key].add(event.user_id)
            self._events_by_date[date_key].append(event)

    def count_unique_users_for_date(self, date_key: str) -> int:
        # Reading: avoid lock for speed; small risk of seeing in-flight update is acceptable for analytics.
        # If you prefer strict consistency, wrap in lock.
        return len(self._users_by_date.get(date_key, set()))

    def get_events_for_date(self, date_key: str) -> List[Dict[str, Any]]:
        events = self._events_by_date.get(date_key, [])
        # Serialize to JSON-friendly dicts
        out: List[Dict[str, Any]] = []
        for e in events:
            out.append(
                {
                    "user_id": e.user_id,
                    "timestamp": e.timestamp.astimezone(timezone.utc).isoformat().replace("+00:00", "Z"),
                    "metadata": e.metadata,
                }
            )
        return out

    def clear(self) -> None:
        with self._lock:
            self._users_by_date.clear()
            self._events_by_date.clear()

# A module-level singleton is typical for serverless (warm starts reuse it).
STORE = InMemoryActivityStore()
