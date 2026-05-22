from __future__ import annotations

import asyncio
import json
from typing import Optional, Dict, Any

import openai

from app.config import OPENAI_API_KEY, OPENAI_MODEL


class OpenAIService:
    """Simple OpenAI wrapper that requests a single JSON action response.

    Methods are async and use a thread to call the blocking OpenAI client.
    If the API key is not configured, callers should handle the None case
    and fail gracefully.
    """

    def __init__(self) -> None:
        self.api_key: Optional[str] = OPENAI_API_KEY
        self.model: str = OPENAI_MODEL
        if self.api_key:
            openai.api_key = self.api_key

    async def plan_action(self, user_task: str, observation: str, allowed_actions: Dict[str, Any], temperature: float = 0.0) -> Dict[str, Any]:
        """Ask the model to return a single JSON object describing the next action.

        The model is instructed to ONLY return valid JSON. The caller must
        validate the returned action against `allowed_actions`.
        Returns a parsed dict on success; raises ValueError on parse/validation errors.
        """
        if not self.api_key:
            raise RuntimeError("OpenAI API key not configured")

        system_prompt = (
            "You are an agent planner. Respond ONLY with a single JSON object. "
            "The JSON must contain keys: 'action' (string), 'args' (object), and 'reason' (string). "
            "Do not include any extra text or code fences. Use only JSON."
        )

        user_prompt = (
            f"User task: {user_task}\n\nObservation:\n{observation}\n\n"
            f"Allowed actions: {list(allowed_actions.keys())}\n\n"
            "Return the next best action as JSON."
        )

        def _call_openai() -> str:
            resp = openai.ChatCompletion.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=temperature,
                max_tokens=512,
            )
            return resp.choices[0].message.content

        content = await asyncio.to_thread(_call_openai)

        # Ensure we only parse JSON content
        try:
            parsed = json.loads(content)
        except Exception as exc:
            raise ValueError(f"OpenAI response was not valid JSON: {exc}\nRaw: {content}")

        if not isinstance(parsed, dict):
            raise ValueError("OpenAI response JSON must be an object")

        if "action" not in parsed or "args" not in parsed:
            raise ValueError("OpenAI response missing required keys 'action' or 'args'")

        return parsed
