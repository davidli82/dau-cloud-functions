from __future__ import annotations
import base64
import json
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from .store import STORE
from .types import ActivityEvent
from .validation import ValidationError, validate_user_id, parse_iso_timestamp, parse_date_yyyy_mm_dd

def _ok(payload: Dict[str, Any]) -> Dict[str, Any]:
    return {"ok": True, **payload}

def _err(code: str, message: str, status_code: int = 400) -> Dict[str, Any]:
    return {"ok": False, "error": {"code": code, "message": message, "status_code": status_code}}

# -------------------------
# Cloud-function callables
# -------------------------

def log_activity(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Log user activity.

    Expected payload:
      { "user_id": "user1", "timestamp": "ISO-8601", "metadata": {...} }
    """
    try:
        user_id = validate_user_id(payload.get("user_id"))
        ts = parse_iso_timestamp(payload.get("timestamp"))
        metadata = payload.get("metadata")
        if metadata is not None and not isinstance(metadata, dict):
            # metadata is optional but must be an object if present
            raise ValidationError("INVALID_METADATA", "metadata must be an object/dict when provided.")
        STORE.log(ActivityEvent(user_id=user_id, timestamp=ts, metadata=metadata))
        return _ok({})
    except ValidationError as e:
        return _err(e.code, e.message, status_code=400)

def get_dau_today(payload: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Return today's DAU (UTC day boundary)."""
    today_key = datetime.now(timezone.utc).date().isoformat()
    return _ok({"date": today_key, "daily_active_users": STORE.count_unique_users_for_date(today_key)})

def get_activities_by_date(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Return all activities for a specific date (YYYY-MM-DD)."""
    try:
        date_key = parse_date_yyyy_mm_dd(payload.get("date"))
        activities = STORE.get_events_for_date(date_key)
        return _ok({"date": date_key, "activities": activities})
    except ValidationError as e:
        return _err(e.code, e.message, status_code=400)

# -------------------------
# AWS Lambda handlers
# -------------------------

def _lambda_json_response(body: Dict[str, Any], status_code: int = 200) -> Dict[str, Any]:
    return {
        "statusCode": status_code,
        "headers": {"content-type": "application/json"},
        "body": json.dumps(body),
    }

def _parse_lambda_event_body(event: Dict[str, Any]) -> Dict[str, Any]:
    body = event.get("body")
    if body is None:
        return {}
    if event.get("isBase64Encoded"):
        body = base64.b64decode(body).decode("utf-8")
    if isinstance(body, (dict, list)):
        # sometimes frameworks already parse it
        return body  # type: ignore[return-value]
    if not isinstance(body, str):
        return {}
    body = body.strip()
    if not body:
        return {}
    try:
        return json.loads(body)
    except Exception:
        # If it's not valid JSON, treat as empty and let validators fail cleanly.
        return {}

def log_activity_lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    payload = _parse_lambda_event_body(event)
    result = log_activity(payload)
    if result["ok"]:
        return _lambda_json_response(result, status_code=200)
    return _lambda_json_response(result, status_code=result["error"].get("status_code", 400))

def get_dau_today_lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    result = get_dau_today({})
    return _lambda_json_response(result, status_code=200)

def get_activities_by_date_lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    # allow date via query string (API Gateway v1/v2) OR JSON body
    qs = event.get("queryStringParameters") or {}
    payload = {}
    if isinstance(qs, dict) and qs.get("date"):
        payload["date"] = qs.get("date")
    else:
        payload = _parse_lambda_event_body(event)
    result = get_activities_by_date(payload)
    if result["ok"]:
        return _lambda_json_response(result, status_code=200)
    return _lambda_json_response(result, status_code=result["error"].get("status_code", 400))
