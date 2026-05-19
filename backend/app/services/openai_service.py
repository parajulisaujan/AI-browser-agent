from typing import Optional

from app.config import OPENAI_API_KEY


class OpenAIService:
    """Placeholder OpenAI integration for future LLM planning."""

    def __init__(self) -> None:
        self.api_key: Optional[str] = OPENAI_API_KEY

    async def generate(self, prompt: str) -> str:
        if not self.api_key:
            return "OpenAI API key not configured. This is a demo placeholder response."

        # TODO: Implement real OpenAI request flow here.
        return "OpenAI request placeholder: LLM planning is not enabled yet."
