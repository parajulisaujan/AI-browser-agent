import asyncio
import uuid
from typing import Any

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from app.agent.runner import AgentRunner
from app.schemas import RunCreate, RunStatus, RunStatusResponse
from app.storage.runs import (
    RunRecord,
    add_log,
    create_run,
    get_run,
    screenshot_available,
    set_status,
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
    # Ensure Playwright subprocesses work on Windows by setting a compatible
    # asyncio event loop policy when available.
    try:
        import platform
        import asyncio

        if platform.system() == "Windows":
            try:
                from asyncio import WindowsSelectorEventLoopPolicy

                asyncio.set_event_loop_policy(WindowsSelectorEventLoopPolicy())
            except Exception:
                # If the selector policy isn't available, ignore and continue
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
        runner = AgentRunner(run_id=run_id, task=task)
        await runner.run()
    except Exception as exc:  # catch unexpected errors and record them
        add_log(run_id, f"Agent run error: {exc}")
        set_status(run_id, RunStatus.failed)


@app.post("/api/runs")
async def create_run_endpoint(run_create: RunCreate) -> Any:
    run_id = uuid.uuid4().hex
    create_run(run_id, run_create.task)
    asyncio.create_task(agent_background_task(run_id, run_create.task))
    return {"run_id": run_id}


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

    for log in record.logs:
        await websocket.send_json({"type": "log", "message": log.message, "timestamp": log.timestamp})

    await websocket.send_json({"type": "status", "status": record.status})

    if record.status in (RunStatus.completed, RunStatus.failed):
        await websocket.close()
        return

    try:
        while True:
            log = await record.queue.get()
            await websocket.send_json({"type": "log", "message": log.message, "timestamp": log.timestamp})
            if log.message == "Screenshot saved":
                await websocket.send_json({"type": "screenshot"})
            if record.status in (RunStatus.completed, RunStatus.failed):
                await websocket.send_json({"type": "status", "status": record.status})
                await websocket.close()
                return
    except WebSocketDisconnect:
        return
    except Exception:
        await websocket.close()
