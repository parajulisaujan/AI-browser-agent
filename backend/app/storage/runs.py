import asyncio
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Set
import time

from app.schemas import RunLog, RunStatus


@dataclass
class RunRecord:
    run_id: str
    task: str
    status: RunStatus = RunStatus.idle
    logs: List[RunLog] = field(default_factory=list)
    emitted_log_keys: Set[str] = field(default_factory=set)
    screenshot_path: Optional[Path] = None
    queue: asyncio.Queue = field(default_factory=asyncio.Queue)


runs: Dict[str, RunRecord] = {}


def create_run(run_id: str, task: str) -> RunRecord:
    record = RunRecord(run_id=run_id, task=task)
    runs[run_id] = record
    return record


def get_run(run_id: str) -> Optional[RunRecord]:
    return runs.get(run_id)


def add_log(run_id: str, message: str, key: Optional[str] = None, source: Optional[str] = None) -> None:
    record = runs.get(run_id)
    if record is None:
        return

    if key is not None:
        if key in record.emitted_log_keys:
            return
        record.emitted_log_keys.add(key)

    log = RunLog(message=message, timestamp=time.time(), source=source)
    record.logs.append(log)

    try:
        record.queue.put_nowait(log)
    except asyncio.QueueFull:
        pass


def set_status(run_id: str, status: RunStatus) -> None:
    record = runs.get(run_id)
    if record is None:
        return
    record.status = status


def set_screenshot_path(run_id: str, path: Path) -> None:
    record = runs.get(run_id)
    if record is None:
        return
    record.screenshot_path = path


def screenshot_available(run_id: str) -> bool:
    record = runs.get(run_id)
    return bool(record and record.screenshot_path and record.screenshot_path.exists())
