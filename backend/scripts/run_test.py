import json
import sys
import time
import urllib.error
import urllib.request

BASE_URL = "http://127.0.0.1:8000"
POLL_INTERVAL_SECONDS = 1
TIMEOUT_SECONDS = 45


def request_json(method: str, path: str, payload: dict | None = None) -> dict:
    url = f"{BASE_URL}{path}"
    data = None
    headers = {}
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"

    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT_SECONDS) as response:
            body = response.read().decode("utf-8")
            return json.loads(body) if body else {}
    except urllib.error.HTTPError as exc:
        error_body = exc.read().decode("utf-8", "replace")
        raise RuntimeError(f"HTTP {exc.code} for {method} {path}: {error_body}") from exc
    except Exception as exc:  # pragma: no cover - simple CLI script
        raise RuntimeError(f"Request failed for {method} {path}: {exc}") from exc


def create_run(task: str) -> dict:
    return request_json("POST", "/api/runs", {"task": task})


def get_run(run_id: str) -> dict:
    return request_json("GET", f"/api/runs/{run_id}")


def get_logs(run: dict) -> list[str]:
    return [entry.get("message", "") for entry in run.get("logs", [])]


def wait_for_state(run_id: str, timeout_seconds: int = TIMEOUT_SECONDS, stop_on_pending_approval: bool = False) -> dict:
    deadline = time.time() + timeout_seconds
    while time.time() < deadline:
        try:
            run = get_run(run_id)
        except Exception:
            time.sleep(POLL_INTERVAL_SECONDS)
            continue

        status = str(run.get("status", "")).lower()
        logs = get_logs(run)
        if status == "completed":
            return run
        if stop_on_pending_approval and any("Approval required: click_element" in message for message in logs):
            return run
        if status == "failed":
            raise RuntimeError(f"Run {run_id} failed before completion")
        time.sleep(POLL_INTERVAL_SECONDS)

    raise TimeoutError(f"Timed out waiting for run {run_id}")


def expect(condition: bool, pass_message: str, fail_message: str, failures: list[str]) -> None:
    if condition:
        print(f"PASS {pass_message}")
    else:
        print(f"FAIL {fail_message}")
        failures.append(fail_message)


def main() -> int:
    failures: list[str] = []

    try:
        extract_run = create_run("Open https://example.com and extract the page title and text.")
        extract_run_id = extract_run["run_id"]
        extract_run_result = wait_for_state(extract_run_id)
        extract_logs = get_logs(extract_run_result)
        extract_log_text = "\n".join(extract_logs)

        expect(
            str(extract_run_result.get("status", "")).lower() == "completed",
            "extract task completed without approval",
            "extract task did not complete",
            failures,
        )
        expect(
            "Approval required: click_element" not in extract_log_text,
            "extract task completed without approval",
            "extract task created pending approval",
            failures,
        )
        expect(
            "Selected action: click_element" not in extract_log_text,
            "extract task did not select click_element",
            "extract task selected click_element",
            failures,
        )

        summarize_run = create_run("Open https://example.com and summarize what the page says.")
        summarize_run_id = summarize_run["run_id"]
        summarize_run_result = wait_for_state(summarize_run_id)
        summarize_logs = get_logs(summarize_run_result)
        summarize_log_text = "\n".join(summarize_logs)

        expect(
            str(summarize_run_result.get("status", "")).lower() == "completed",
            "summarize task completed without approval",
            "summarize task did not complete",
            failures,
        )
        expect(
            "Approval required: click_element" not in summarize_log_text,
            "summarize task completed without approval",
            "summarize task created pending approval",
            failures,
        )
        expect(
            "Selected action: click_element" not in summarize_log_text,
            "summarize task did not select click_element",
            "summarize task selected click_element",
            failures,
        )

        click_run = create_run("Open https://example.com and click Learn more.")
        click_run_id = click_run["run_id"]
        click_run_result = wait_for_state(click_run_id, stop_on_pending_approval=True)
        click_logs = get_logs(click_run_result)
        click_log_text = "\n".join(click_logs)

        expect(
            "Selected action: click_element" in click_log_text,
            "click task requested approval",
            "click task did not select click_element",
            failures,
        )

        pending = request_json("GET", f"/api/runs/{click_run_id}/pending-approval")
        expect(
            bool(pending.get("has_pending_approval")) and pending.get("action") == "click_element",
            "click task created pending approval",
            "click task did not create pending approval",
            failures,
        )
        expect(
            pending.get("args", {}).get("selector") == "a",
            "pending approval selector is a",
            f"pending approval selector was {pending.get('args', {}).get('selector')}",
            failures,
        )

        approve_response = request_json("POST", f"/api/runs/{click_run_id}/approve")
        expect(
            approve_response.get("status") == "approved",
            "approve endpoint accepted the action",
            f"approve endpoint returned {approve_response}",
            failures,
        )

        final_run = wait_for_state(click_run_id, timeout_seconds=45)
        final_logs = get_logs(final_run)
        final_log_text = "\n".join(final_logs)

        expect(
            "User approved: click_element" in final_log_text,
            "approve executed click once",
            "approval confirmation was not logged",
            failures,
        )
        expect(
            "Executing approved action: click_element" in final_log_text,
            "approve executed click once",
            "approved action was not executed",
            failures,
        )
        expect(
            "click_element: Clicked selector a" in final_log_text,
            "approve executed click once",
            "click action was not logged as executed",
            failures,
        )
        expect(
            str(final_run.get("status", "")).lower() == "completed",
            "click task completed after approval",
            "click task did not complete after approval",
            failures,
        )

    except Exception as exc:
        print(f"FAIL backend test run: {exc}")
        return 1

    if failures:
        print("\nRegression checks failed.")
        return 1

    print("\nAll backend approval regression checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
