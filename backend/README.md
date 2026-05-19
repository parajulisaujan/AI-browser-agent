# AI Browser Agent Backend

This backend powers the AI Browser Agent MVP.

## Features

- FastAPI REST endpoints for starting and querying runs
- WebSocket streaming for real-time logs
- Playwright browser automation with Chromium
- Screenshot storage in `backend/tmp/screenshots`
- In-memory run state storage for MVP simplicity
- OpenAI integration placeholder

## Setup

1. Create a virtual environment:

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

2. Install dependencies:

   ```powershell
   pip install -r requirements.txt
   ```

3. Install Playwright browsers:

   ```powershell
   playwright install
   ```

4. Run the server:

   ```powershell
   uvicorn app.main:app --reload --port 8000
   ```

## Notes

- The backend reads `OPENAI_API_KEY` from `.env` if present.
- If no API key is configured, the OpenAI service remains a placeholder.
