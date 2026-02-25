from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Dict, Optional

@dataclass(frozen=True)
class ActivityEvent:
    user_id: str
    timestamp: datetime
    metadata: Optional[Dict[str, Any]] = None
