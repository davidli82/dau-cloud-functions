from __future__ import annotations
from fastapi import FastAPI
from pydantic import BaseModel, Field
from typing import Any, Dict, Optional

from .handlers import log_activity, get_dau_today, get_activities_by_date

app = FastAPI(title="DAU In-Memory Service")

class LogActivityBody(BaseModel):
    user_id: str = Field(..., examples=["user1"])
    timestamp: str = Field(..., examples=["2026-02-24T12:34:56Z"])
    metadata: Optional[Dict[str, Any]] = None

@app.post("/log_activity")
def log_activity_route(body: LogActivityBody):
    return log_activity(body.model_dump())

@app.get("/dau_today")
def dau_today_route():
    return get_dau_today({})

@app.get("/activities_by_date")
def activities_by_date_route(date: str):
    return get_activities_by_date({"date": date})
