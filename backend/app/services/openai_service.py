from __future__ import annotations

import asyncio
import json
from typing import Dict, Any

from openai import OpenAI

from app.config import OPENAI_API_KEY, OPENAI_MODEL


class OpenAIService:
    """Wrapper to ask the model for a single JSON action response.

    The method is async and runs the blocking SDK call on a thread. If no
    API key is configured the caller should handle the RuntimeError.
    """

    def __init__(self) -> None:
        self.api_key = OPENAI_API_KEY
        self.model = OPENAI_MODEL
        self.client = OpenAI(api_key=self.api_key) if self.api_key else None

    async def plan_action(self, user_task: str, observation: str, allowed_actions: Dict[str, Any], temperature: float = 0.0) -> Dict[str, Any]:
        if not self.client:
            raise RuntimeError("OpenAI API key not configured")

        system_prompt = (
            "You are an agent planner. Respond ONLY with a single JSON object. "
            "The JSON must contain keys: 'action' (string), 'args' (object), and 'reason' (string). "
            "Only choose 'click_element' when the user explicitly asks to click, tap, press, open a link, follow a link, or select something. "
            "Only choose 'type_text' when the user explicitly asks to type, enter, fill, input, search, or write text. "
            "If the task is to extract or summarize page content, choose 'complete' after the text has been gathered. "
            "Do not infer a click or type action from visible text like 'Learn more'."
        )

        user_prompt = (
            f"User task: {user_task}\n\nObservation:\n{observation}\n\n"
            f"Allowed actions: {list(allowed_actions.keys())}\n\n"
            "If the task explicitly asks to click something, inspect the extracted page text and choose a simple selector such as 'a' or a CSS selector that appears relevant. "
            "Then return a 'click_element' action that will go through human approval. "
            "If the task is only to extract or summarize content, return 'complete'. "
            "Return the next best action as JSON."
        )

        def _call() -> str:
            resp = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "system", "content": system_prompt}, {"role": "user", "content": user_prompt}],
                temperature=temperature,
                max_tokens=512,
            )
            if not resp.choices:
                raise ValueError("OpenAI response contained no choices")
            content = getattr(resp.choices[0], "message", {}).get("content") if isinstance(resp.choices[0], dict) else getattr(resp.choices[0].message, "content", None)
            if not content:
                raise ValueError("OpenAI response message has no content")
            return content

        content = await asyncio.to_thread(_call)

        try:
            parsed = json.loads(content)
        except Exception as exc:
            raise ValueError(f"OpenAI response was not valid JSON: {exc}\nRaw: {content}")

        if not isinstance(parsed, dict):
            raise ValueError("OpenAI response JSON must be an object")

        action = parsed.get("action")
        args = parsed.get("args")
        reason = parsed.get("reason")

        if not isinstance(action, str) or not action:
            raise ValueError(f"OpenAI response action is invalid: {action}\nRaw: {content}")
        if not isinstance(args, dict):
            raise ValueError(f"OpenAI response args must be an object: {args}\nRaw: {content}")
        if not isinstance(reason, str):
            raise ValueError(f"OpenAI response reason must be a string: {reason}\nRaw: {content}")
        if action not in allowed_actions:
            raise ValueError(f"OpenAI response action '{action}' is not allowed\nRaw: {content}")

        return parsed
