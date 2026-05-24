"""Thin async OpenAI-compatible client with retries + JSON-mode helper."""
from __future__ import annotations

import json
import logging
from typing import Any, Type, TypeVar

from openai import AsyncOpenAI
from pydantic import BaseModel
from tenacity import retry, stop_after_attempt, wait_exponential

from .config import settings

log = logging.getLogger(__name__)
T = TypeVar("T", bound=BaseModel)

_client: AsyncOpenAI | None = None


def _get_client() -> AsyncOpenAI:
    """Lazy client — lets tests patch chat() without needing real creds at import time."""
    global _client
    if _client is None:
        if not settings.api_key:
            raise RuntimeError(
                "OPENAI_API_KEY is not set. Copy .env.example to .env and add credentials."
            )
        _client = AsyncOpenAI(api_key=settings.api_key, base_url=settings.base_url)
    return _client


@retry(stop=stop_after_attempt(3), wait=wait_exponential(min=1, max=10))
async def chat(
    system: str,
    user: str,
    model: str | None = None,
    json_mode: bool = False,
    temperature: float = 0.3,
) -> str:
    """Single-turn chat completion."""
    response = await _get_client().chat.completions.create(
        model=model or settings.default_model,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        response_format={"type": "json_object"} if json_mode else None,
        temperature=temperature,
    )
    return response.choices[0].message.content or ""


async def chat_structured(
    system: str,
    user: str,
    schema: Type[T],
    model: str | None = None,
    temperature: float = 0.2,
) -> T:
    """Chat with Pydantic-validated JSON output. Retries parse failures."""
    schema_hint = json.dumps(schema.model_json_schema(), indent=2)
    full_system = (
        f"{system}\n\nRespond with ONLY a single JSON object matching this schema:\n"
        f"```json\n{schema_hint}\n```\nNo prose, no markdown fences."
    )
    raw = await chat(full_system, user, model=model, json_mode=True, temperature=temperature)
    try:
        return schema.model_validate_json(raw)
    except Exception as e:
        log.warning("Schema parse failed, retrying with repair hint: %s", e)
        repair = await chat(
            full_system,
            f"Previous output failed validation: {e}\n\nOriginal request:\n{user}\n\nReturn corrected JSON.",
            model=model,
            json_mode=True,
            temperature=0.0,
        )
        return schema.model_validate_json(repair)
