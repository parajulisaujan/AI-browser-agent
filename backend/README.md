# AI Browser Agent Backend

This backend powers the AI Browser Agent MVP.

## Features

- FastAPI REST endpoints for starting and querying runs
- WebSocket streaming for real-time logs
- Selenium WebDriver automation with Chrome/Chromium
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

3. Ensure a recent Chrome/Chromium is installed. The project uses `webdriver-manager` to
   download a compatible ChromeDriver automatically when running the server.

4. Run the server:

   ```powershell
   uvicorn app.main:app --reload --port 8000
   ```

## Notes

- The backend reads `OPENAI_API_KEY` from `.env` if present. If no API key is configured
   the OpenAI service will run in fallback mode.
