from __future__ import annotations

from typing import List

import httpx

from ..core.config import Settings
from ..schemas.analyze import SearchResult
from .exceptions import SearchError

TAVILY_URL = "https://api.tavily.com/search"


async def search_web(*, query: str, settings: Settings, max_results: int = 35) -> List[SearchResult]:
    """Query the Tavily API and normalize the response."""

    if not settings.tavily_api_key:
        return []

    payload = {
        "api_key": settings.tavily_api_key,
        "query": query,
        "max_results": max_results,
        "search_depth": settings.tavily_search_depth,
        "include_answer": False,
    }

    async with httpx.AsyncClient(timeout=settings.request_timeout_seconds) as client:
        response = await client.post(TAVILY_URL, json=payload, timeout=settings.request_timeout_seconds)

    if response.is_error:
        raise SearchError(f"Search failed: {response.status_code} {response.text[:200]}")

    results = response.json().get("results", [])
    normalized: List[SearchResult] = []
    for item in results:
        normalized.append(
            SearchResult(
                title=item.get("title", ""),
                url=item.get("url", ""),
                snippet=item.get("snippet", item.get("content", "")),
            )
        )

    return normalized
