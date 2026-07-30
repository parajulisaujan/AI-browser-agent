import asyncio
import uuid
from typing import Any

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from app.agent.runner import AgentRunner
from app.schemas import PendingApprovalResponse, RunCreate, RunStatus, RunStatusResponse
from app.storage.runs import (
    RunRecord,
    add_log,
    create_run,
    get_pending_approval,
    get_run,
    screenshot_available,
    set_pending_approval,
    set_status,
    runs,
)
from app.config import SCREENSHOT_DIR


app = FastAPI(title="AI Browser Agent Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def startup_event() -> None:
    try:
        import platform
        import asyncio

        if platform.system() == "Windows":
            try:
                from asyncio import WindowsSelectorEventLoopPolicy

                asyncio.set_event_loop_policy(WindowsSelectorEventLoopPolicy())
            except Exception:
                pass
    except Exception:
        pass

    SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)


def get_run_response(record: RunRecord) -> RunStatusResponse:
    return RunStatusResponse(
        status=record.status,
        logs=record.logs,
        screenshot_available=screenshot_available(record.run_id),
    )


async def agent_background_task(run_id: str, task: str) -> None:
    try:
        record = get_run(run_id)
        if record is not None:
            record.agent_runner = AgentRunner(run_id=run_id, task=task)
            runner = record.agent_runner
        else:
            runner = AgentRunner(run_id=run_id, task=task)
        await runner.run()
    except Exception as exc:
        add_log(run_id, f"Agent run error: {exc}")
        set_status(run_id, RunStatus.failed)


@app.post("/api/runs")
async def create_run_endpoint(run_create: RunCreate) -> Any:
    run_id = uuid.uuid4().hex
    create_run(run_id, run_create.task)
    add_log(run_id, "Run started", key="run_started", source="main.py")
    asyncio.create_task(agent_background_task(run_id, run_create.task))
    return {"run_id": run_id}


@app.get("/api/dev/latest-run-logs")
def latest_run_logs() -> Any:
    if not runs:
        return {"run_id": None, "logs": [], "counts": {}}

    # dict preserves insertion order; latest run is last key
    latest_run_id = next(reversed(runs))
    record = runs[latest_run_id]

    raw_logs = [
        {"message": l.message, "timestamp": l.timestamp, "source": getattr(l, "source", None)}
        for l in record.logs
    ]

    counts: dict[str, int] = {}
    for l in record.logs:
        counts[l.message] = counts.get(l.message, 0) + 1

    return {
        "run_id": latest_run_id,
        "logs": raw_logs,
        "counts": counts,
        "task_received_duplicates": counts.get("Task received", 0) > 1,
        "launching_browser_duplicates": counts.get("Launching browser", 0) > 1,
    }


@app.get("/api/runs/{run_id}/pending-approval")
async def get_pending_approval_endpoint(run_id: str) -> PendingApprovalResponse:
    approval = get_pending_approval(run_id)
    if approval is None:
        return PendingApprovalResponse(has_pending_approval=False)
    return PendingApprovalResponse(
        has_pending_approval=True,
        action=approval.action,
        args=approval.args,
        reason=approval.reason,
    )


@app.post("/api/runs/{run_id}/approve")
async def approve_pending_action(run_id: str) -> Any:
    record = get_run(run_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Run not found")

    approval = get_pending_approval(run_id)
    if approval is None:
        return {"status": "ok", "message": "No pending approval"}

    add_log(run_id, f"User approved: {approval.action}", source="main.py")
    set_pending_approval(run_id, None)
    if record.agent_runner is not None:
        await record.agent_runner.resume_after_approval(True)
    return {"status": "approved", "action": approval.action, "args": approval.args}


@app.post("/api/runs/{run_id}/reject")
async def reject_pending_action(run_id: str) -> Any:
    record = get_run(run_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Run not found")

    approval = get_pending_approval(run_id)
    if approval is None:
        return {"status": "ok", "message": "No pending approval"}

    add_log(run_id, f"User rejected: {approval.action}", source="main.py")
    set_pending_approval(run_id, None)
    if record.agent_runner is not None:
        await record.agent_runner.resume_after_approval(False)
    set_status(run_id, RunStatus.completed)
    return {"status": "rejected", "action": approval.action}


@app.get("/api/dev/openai-config-check")
def openai_config_check() -> Any:
    from app.config import OPENAI_API_KEY, OPENAI_MODEL
    
    has_key = bool(OPENAI_API_KEY and OPENAI_API_KEY.strip() and not OPENAI_API_KEY.startswith("PASTE"))
    openai_available = False
    try:
        import openai
        openai_available = True
    except ImportError:
        pass
    
    return {
        "has_api_key": has_key,
        "model": OPENAI_MODEL,
        "openai_package_available": openai_available,
        "message": "OpenAI integration is ready" if has_key else "OpenAI API key not configured; fallback mode will be used",
    }


@app.get("/api/runs/{run_id}")
async def read_run(run_id: str) -> RunStatusResponse:
    record = get_run(run_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Run not found")
    return get_run_response(record)


@app.get("/api/runs/{run_id}/screenshot")
async def get_screenshot(run_id: str) -> FileResponse:
    record = get_run(run_id)
    if record is None or record.screenshot_path is None or not record.screenshot_path.exists():
        raise HTTPException(status_code=404, detail="Screenshot not available")
    return FileResponse(path=record.screenshot_path, media_type="image/png")


@app.websocket("/ws/runs/{run_id}")
async def websocket_run_logs(websocket: WebSocket, run_id: str) -> None:
    await websocket.accept()
    record = get_run(run_id)
    if record is None:
        await websocket.close(code=1008)
        return

    initial_logs = list(record.logs)
    seen_logs = {(log.message, log.timestamp) for log in initial_logs}

    def log_contains_screenshot(log_message: str) -> bool:
        return "screenshot" in log_message.lower()

    for log in initial_logs:
        await websocket.send_json({"type": "log", "message": log.message, "timestamp": log.timestamp})
        if log_contains_screenshot(log.message):
            await websocket.send_json({"type": "screenshot"})

    await websocket.send_json({"type": "status", "status": record.status})

    if record.status in (RunStatus.completed, RunStatus.failed):
        await websocket.close()
        return

    # Consume any queued logs that were added before the socket connection was fully established.
    # These may duplicate the initial log replay, so skip any already-seen entries.
    while True:
        try:
            queued_log = record.queue.get_nowait()
        except asyncio.QueueEmpty:
            break

        if (queued_log.message, queued_log.timestamp) in seen_logs:
            continue

        seen_logs.add((queued_log.message, queued_log.timestamp))
        await websocket.send_json({"type": "log", "message": queued_log.message, "timestamp": queued_log.timestamp})
        if log_contains_screenshot(queued_log.message):
            await websocket.send_json({"type": "screenshot"})
        if record.status in (RunStatus.completed, RunStatus.failed):
            await websocket.send_json({"type": "status", "status": record.status})
            await websocket.close()
            return

    try:
        while True:
            log = await record.queue.get()
            if (log.message, log.timestamp) in seen_logs:
                continue

            seen_logs.add((log.message, log.timestamp))
            await websocket.send_json({"type": "log", "message": log.message, "timestamp": log.timestamp})
            if log_contains_screenshot(log.message):
                await websocket.send_json({"type": "screenshot"})
            if record.status in (RunStatus.completed, RunStatus.failed):
                await websocket.send_json({"type": "status", "status": record.status})
                await websocket.close()
                return
    except WebSocketDisconnect:
        return
    except Exception:
        await websocket.close()
