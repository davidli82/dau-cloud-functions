from __future__ import annotations
from datetime import datetime, timezone, timedelta

from dau_service.handlers import log_activity, get_dau_today, get_activities_by_date
from dau_service.store import STORE

def setup_function():
    STORE.clear()

def test_log_activity_success_and_dau_unique():
    # Same user multiple events -> counted once
    r1 = log_activity({"user_id": "user1", "timestamp": "2026-02-24T10:00:00Z", "metadata": {"action": "view"}})
    r2 = log_activity({"user_id": "user1", "timestamp": "2026-02-24T11:00:00Z"})
    r3 = log_activity({"user_id": "user2", "timestamp": "2026-02-24T12:00:00+00:00"})
    assert r1["ok"] and r2["ok"] and r3["ok"]

    # DAU today depends on real today; so query for specific date via activities to validate uniqueness.
    activities = get_activities_by_date({"date": "2026-02-24"})
    assert activities["ok"]
    assert len(activities["activities"]) == 3

    # Count unique users for that date by calling store internal (unit-level)
    assert STORE.count_unique_users_for_date("2026-02-24") == 2

def test_invalid_user_id():
    r = log_activity({"user_id": "", "timestamp": "2026-02-24T10:00:00Z"})
    assert not r["ok"]
    assert r["error"]["code"] == "INVALID_USER_ID"

    r2 = log_activity({"user_id": "user with spaces", "timestamp": "2026-02-24T10:00:00Z"})
    assert not r2["ok"]
    assert r2["error"]["code"] == "INVALID_USER_ID"

def test_invalid_timestamp():
    r = log_activity({"user_id": "user1", "timestamp": ""})
    assert not r["ok"]
    assert r["error"]["code"] == "INVALID_TIMESTAMP"

    r2 = log_activity({"user_id": "user1", "timestamp": "not-a-timestamp"})
    assert not r2["ok"]
    assert r2["error"]["code"] == "INVALID_TIMESTAMP"

def test_get_activities_by_date_invalid_date():
    r = get_activities_by_date({"date": "02-24-2026"})
    assert not r["ok"]
    assert r["error"]["code"] == "INVALID_DATE"

def test_get_dau_today_counts_only_today_utc():
    # Insert an event for today (UTC) and one for yesterday (UTC)
    now = datetime.now(timezone.utc)
    today = now.date().isoformat()
    yesterday = (now - timedelta(days=1)).date().isoformat()

    log_activity({"user_id": "u1", "timestamp": now.isoformat()})
    log_activity({"user_id": "u2", "timestamp": (now - timedelta(days=1)).isoformat()})

    r = get_dau_today({})
    assert r["ok"]
    assert r["date"] == today
    assert r["daily_active_users"] == 1
    assert STORE.count_unique_users_for_date(yesterday) == 1
