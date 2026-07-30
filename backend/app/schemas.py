from __future__ import annotations
from enum import Enum
from pydantic import BaseModel
from typing import List, Optional


class RunStatus(str, Enum):
    idle = "idle"
    running = "running"
    completed = "completed"
    failed = "failed"


class RunCreate(BaseModel):
    task: str


class RunLog(BaseModel):
    message: str
    timestamp: float
    source: Optional[str] = None


class RunStatusResponse(BaseModel):
    status: RunStatus
    logs: List[RunLog]
    screenshot_available: bool


class PendingApprovalResponse(BaseModel):
    has_pending_approval: bool
    action: Optional[str] = None
    args: Optional[dict] = None
    reason: Optional[str] = None


class RunInfo(BaseModel):
    run_id: str
    task: str
    status: RunStatus
    logs: List[RunLog]
    screenshot_available: bool
