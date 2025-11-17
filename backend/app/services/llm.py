from __future__ import annotations

import httpx

from ..core.config import Settings
from .exceptions import LLMError

OPENROUTER_CHAT_URL = "https://openrouter.ai/api/v1/chat/completions"


async def call_openrouter_chat(
    *,
    settings: Settings,
    messages: list[dict],
    model: str | None = None,
    temperature: float = 0.2,
) -> str:
    """Low-level helper for invoking OpenRouter chat completions."""

    if not settings.openrouter_api_key:
        raise LLMError("Missing OPENROUTER_API_KEY")

    payload = {
        "model": model or settings.openrouter_model,
        "temperature": temperature,
        "messages": messages,
    }

    headers = {
        "Authorization": f"Bearer {settings.openrouter_api_key}",
        "Content-Type": "application/json",
        "HTTP-Referer": settings.openrouter_referer,
        "X-Title": settings.openrouter_app_title,
    }

    async with httpx.AsyncClient(timeout=settings.request_timeout_seconds) as client:
        response = await client.post(
            OPENROUTER_CHAT_URL,
            json=payload,
            headers=headers,
            timeout=settings.request_timeout_seconds,
        )

    if response.is_error:
        raise LLMError(f"OpenRouter request failed: {response.status_code} {response.text}")

    data = response.json()
    try:
        return data["choices"][0]["message"]["content"].strip()
    except (KeyError, IndexError) as exc:
        raise LLMError("Malformed OpenRouter response") from exc


async def call_llm(
    *,
    settings: Settings,
    system_prompt: str,
    user_prompt: str,
    model: str | None = None,
    temperature: float = 0.2,
) -> str:
    """Convenience wrapper for text-only prompts."""

    messages: list[dict] = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})
    messages.append({"role": "user", "content": user_prompt})
    return await call_openrouter_chat(
        settings=settings, messages=messages, model=model, temperature=temperature
    )
