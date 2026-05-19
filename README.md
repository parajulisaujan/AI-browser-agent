# AI Browser Agent

A portfolio-level MVP that connects a Next.js frontend with a Python FastAPI backend and Playwright browser automation.

## What it does

- Accepts natural-language browser tasks from the UI
- Starts a backend agent run
- Launches Chromium with Playwright
- Opens `https://example.com`
- Extracts title and visible page text
- Captures a screenshot
- Streams progress logs over WebSocket
- Displays real-time logs and screenshot preview in the UI

## Structure

- `backend/`: FastAPI application and browser automation logic
- `frontend/`: Next.js TypeScript app with Tailwind CSS

## Getting started

### Backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
playwright install
uvicorn app.main:app --reload --port 8000
```

### Frontend

```powershell
cd frontend
npm install
npm run dev
```

## Future roadmap

- Add LLM planning and tool selection
- Support arbitrary URL navigation and interactions
- Add persistence beyond memory
- Add authentication and user sessions
- Add Docker support
