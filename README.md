# AI Browser Agent

AI Browser Agent is a lightweight browser automation demo that combines a FastAPI backend, a Next.js frontend, Playwright-driven browser actions, and OpenAI-based planning. It can interpret browser tasks, gather page content, capture screenshots, and support human approval for interactive click and type actions.

## Overview

The project provides a simple web UI for submitting natural-language browser tasks. The backend launches a browser session, observes the page, and uses an LLM planner to decide whether to extract text, summarize content, or request human approval before clicking or typing.

## Features

- Natural-language task submission from the web UI
- FastAPI backend with run lifecycle and log streaming
- Playwright-based browser automation
- OpenAI-assisted planning for browser actions
- Final answer card with extracted or summarized results
- Screenshot preview for completed runs
- Human approval mode for click and type interactions
- Safety guardrails that block risky actions by default
- Regression test script for approval behavior

## Tech Stack

- Backend: Python, FastAPI, Playwright, OpenAI SDK
- Frontend: Next.js, React, TypeScript
- Browser automation: Playwright
- Communication: REST API and WebSocket logs

## Safety Design

- Click and type actions require human approval before execution.
- Dangerous or sensitive interactions are blocked by the backend workflow.
- The agent is designed for safe, read-only browsing tasks unless explicitly approved.

## Setup on Windows PowerShell

### 1. Backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
playwright install
copy .env.example .env
```

Then edit the generated [.env](backend/.env.example) file and set your OpenAI key if you want planner features enabled.

Run the backend:

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
$env:PYTHONPATH = (Get-Location).Path
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

### 2. Frontend

```powershell
cd frontend
npm install
npm run dev
```

Open the frontend at http://localhost:3000 once it starts.

## OpenAI API Key

To enable OpenAI planning, place your API key in [backend/.env](backend/.env.example) using the format shown in the example file.

Important:
- Do not commit your .env file.
- Keep your API key private.

## Screenshots

The following screenshots are intended for the documentation. The image files live in [docs/images](docs/images).

![Main UI](docs/images/main-ui.png)

![Final Answer Card](docs/images/final-answer-card.png)

![Human Approval Mode](docs/images/approval-card.png)

![Browser Screenshot Preview](docs/images/screenshot-preview.png)

> Placeholder images have been linked for the documentation. If the frontend is running locally, you can replace these files with real captures from the UI.

## Example Tasks

Try these tasks in the UI:

- Open https://example.com and summarize what the page says.
- Open https://example.com and extract the page title and text.
- Open https://example.com and click Learn more.

## Regression Test

The backend regression script validates approval behavior for extract, summarize, and click tasks.

Make sure the backend is running, then run:

```powershell
cd backend
python scripts/run_test.py
```

## Troubleshooting

- Port 8000 already in use: stop the existing process or choose a different port.
- Port 3000 already in use: stop the existing process or pick another port.
- npm not recognized: install Node.js and ensure npm is on your PATH.
- uvicorn not found: activate the virtual environment and reinstall backend requirements.
- OpenAI quota or billing issue: the planner may fall back to a simpler flow if the API key is unavailable or rate-limited.

## Project Structure

- [backend](backend): FastAPI app, browser automation logic, and regression tests
- [frontend](frontend): Next.js UI for submitting tasks and viewing results
