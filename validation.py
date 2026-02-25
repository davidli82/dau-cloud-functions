from __future__ import annotations
from datetime import datetime, timezone
from typing import Any, Dict, Optional, Tuple
import re

USER_ID_RE = re.compile(r"^[A-Za-z0-9_\-]{1,128}$")  # simple + safe

class ValidationError(ValueError):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message

def validate_user_id(user_id: Any) -> str:
    if not isinstance(user_id, str) or not user_id.strip():
        raise ValidationError("INVALID_USER_ID", "user_id must be a non-empty string.")
    if not USER_ID_RE.match(user_id):
        raise ValidationError(
            "INVALID_USER_ID",
            "user_id contains invalid characters. Allowed: letters, digits, underscore, dash (1-128 chars).",
        )
    return user_id

def parse_iso_timestamp(ts: Any) -> datetime:
    if not isinstance(ts, str) or not ts.strip():
        raise ValidationError("INVALID_TIMESTAMP", "timestamp must be a non-empty ISO 8601 string.")

    # Support a common 'Z' suffix for UTC
    raw = ts.strip()
    if raw.endswith("Z"):
        raw = raw[:-1] + "+00:00"

    try:
        dt = datetime.fromisoformat(raw)
    except Exception:
        raise ValidationError(
            "INVALID_TIMESTAMP",
            "timestamp must be in ISO 8601 format (e.g., 2026-02-24T12:34:56Z or 2026-02-24T12:34:56+00:00).",
        )

    # Normalize to aware UTC (best practice for consistent day-bucketing)
    if dt.tzinfo is None:
        # Treat naive timestamps as UTC (documented assumption)
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)

def parse_date_yyyy_mm_dd(date_str: Any) -> str:
    if not isinstance(date_str, str) or not date_str.strip():
        raise ValidationError("INVALID_DATE", "date must be a non-empty string in YYYY-MM-DD format.")
    s = date_str.strip()
    try:
        datetime.strptime(s, "%Y-%m-%d")
    except Exception:
        raise ValidationError("INVALID_DATE", "date must be in YYYY-MM-DD format.")
    return s
