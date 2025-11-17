from __future__ import annotations

import asyncio
import json
import logging
from typing import Dict, Sequence

from fastapi import UploadFile

from ..core import prompts
from ..core.config import Settings
from ..schemas.analyze import AnalyzeVideoResponse, ClaimCandidate, ClaimResult, SearchResult
from .exceptions import LLMError
from .llm import call_llm
from .search import search_web
from .video import cleanup_file, resolve_video_file
from .video_understanding import understand_video

logger = logging.getLogger(__name__)


async def run_fact_check(
    *,
    video_url: str | None,
    upload: UploadFile | None,
    upload_id: str | None,
    settings: Settings,
    user_comment: str | None = None,
) -> AnalyzeVideoResponse:
    """High-level orchestration for video understanding, search, LLM calls, and Instagram summary."""

    if upload_id:
        logger.info("upload_id=%s received but storage lookup is not yet implemented", upload_id)

    video_path, should_cleanup = await resolve_video_file(
        video_url=video_url, upload=upload, settings=settings
    )

    try:
        # Step 1: Use Gemini to understand video content (visual + audio analysis)
        logger.info("Analyzing video with Gemini (visual + audio)...")
        video_summary = await understand_video(video_path=video_path, settings=settings)
        logger.info(f"Video analysis complete ({len(video_summary)} chars)")
        logger.info(f"First 300 chars: {video_summary[:300]}...")

    finally:
        if should_cleanup:
            await cleanup_file(video_path)

    # Step 2: Generate Instagram-ready reply from video analysis with Gemini
    logger.info("Generating Instagram-ready reply...")
    instagram_reply = await generate_simple_instagram_reply(
        video_summary=video_summary,
        user_comment=user_comment,
        settings=settings,
    )

    # Create response with simplified structure
    response = AnalyzeVideoResponse(
        video_summary=video_summary,
        claims=[],  # No fact-checking
        raw_transcript=video_summary,  # Use video summary as transcript
        instagram_reply=instagram_reply,
    )

    return response


async def extract_claims(*, transcript: str, settings: Settings) -> Sequence[ClaimCandidate]:
    user_prompt = prompts.build_claim_extraction_user_prompt(transcript)
    raw_response = await call_llm(
        settings=settings,
        system_prompt=prompts.CLAIM_EXTRACTION_SYSTEM_PROMPT,
        user_prompt=user_prompt,
        model=settings.summary_model,  # Use Gemini for reliable JSON output
        temperature=0.3,
    )

    logger.info(f"Claim extraction FULL raw response: {raw_response}")

    # Try to clean up the response if it has markdown fences
    cleaned_response = raw_response.strip()
    if cleaned_response.startswith("```"):
        # Remove markdown code fences
        cleaned_response = cleaned_response.split("```json")[-1] if "```json" in cleaned_response else cleaned_response.split("```")[-1]
        cleaned_response = cleaned_response.rsplit("```", 1)[0].strip()

    try:
        data = json.loads(cleaned_response)
    except json.JSONDecodeError as exc:
        logger.error(f"Failed to parse JSON. Raw response: {raw_response}")
        raise LLMError(f"Claim extraction returned invalid JSON: {str(exc)}") from exc

    # Handle different response formats
    if isinstance(data, dict):
        # Sometimes LLMs return {"claims": [...]} instead of [...]
        if "claims" in data:
            data = data["claims"]
        elif "items" in data:
            data = data["items"]
        else:
            logger.error(f"Unexpected dict format: {data}")
            data = []

    claims: list[ClaimCandidate] = []
    if isinstance(data, list):
        for item in data:
            try:
                # Handle both string items and dict items
                if isinstance(item, str):
                    claims.append(ClaimCandidate(text=item))
                elif isinstance(item, dict):
                    claims.append(ClaimCandidate(**item))
            except Exception as exc:
                logger.warning(f"Skipping malformed claim entry: {item}, error: {exc}")
                continue
    else:
        logger.error(f"Expected list, got: {type(data)}")

    if not claims:
        logger.error(f"No claims extracted. Video summary length: {len(transcript)}, Parsed data: {data}")
        # Create a generic claim from the summary if no specific claims found
        logger.warning("Creating a generic claim from the video summary as fallback")
        claims = [ClaimCandidate(text=f"The video discusses: {transcript[:200]}...")]

    return claims[:13]


async def gather_search_results(
    *, claims: Sequence[ClaimCandidate], settings: Settings
) -> Dict[str, Sequence[SearchResult]]:
    semaphore = asyncio.Semaphore(4)
    grouped: dict[str, Sequence[SearchResult]] = {}

    async def _fetch(claim: ClaimCandidate) -> None:
        async with semaphore:
            try:
                results = await search_web(query=claim.text, settings=settings)
            except Exception as exc:  # pragma: no cover - quick log path
                logger.warning("Search failed for claim '%s': %s", claim.text, exc)
                grouped[claim.text] = []
                return
            grouped[claim.text] = results

    await asyncio.gather(*[_fetch(claim) for claim in claims])
    return grouped


async def perform_fact_check(
    *,
    transcript: str,
    claims: Sequence[ClaimCandidate],
    grouped_results: dict[str, Sequence[SearchResult]],
    settings: Settings,
    user_comment: str | None = None,
) -> dict:
    user_prompt = prompts.build_fact_check_user_prompt(
        transcript=transcript, claims=claims, grouped_results=grouped_results, user_comment=user_comment
    )
    raw_response = await call_llm(
        settings=settings,
        system_prompt=prompts.FACT_CHECK_SYSTEM_PROMPT,
        user_prompt=user_prompt,
        temperature=0.1,
    )

    try:
        data = json.loads(raw_response)
    except json.JSONDecodeError as exc:
        raise LLMError("Fact-checking response was not valid JSON") from exc

    data.setdefault("raw_transcript", transcript)
    return data


async def generate_simple_instagram_reply(
    *,
    video_summary: str,
    user_comment: str | None,
    settings: Settings,
) -> str:
    """Generate a concise, Instagram-friendly reply using Gemini."""

    user_comment_context = ""
    if user_comment:
        user_comment_context = f"\nUser's comment: {user_comment}\n"

    user_prompt = (
        "You are creating a reply to an Instagram comment about this video.\n\n"
        f"{user_comment_context}\n"
        f"Video Analysis:\n{video_summary}\n\n"
        "Create a concise, engaging Instagram comment reply that:\n"
        "1. Summarizes the key points from the video\n"
        "2. Highlights interesting or important information\n"
        "3. Uses a friendly, conversational tone\n"
        "4. Keeps it under 200 words\n"
        "5. Uses 1-2 relevant emojis if appropriate\n\n"
        "Return ONLY the text of the Instagram reply, no JSON, no markdown."
    )

    instagram_reply = await call_llm(
        settings=settings,
        system_prompt="You are a helpful assistant that creates engaging Instagram comment replies.",
        user_prompt=user_prompt,
        model=settings.summary_model,
        temperature=0.7,
    )

    return instagram_reply


async def generate_instagram_summary(
    *,
    video_summary: str,
    claims: list[dict],
    user_comment: str | None,
    settings: Settings,
) -> str:
    """Generate a concise, Instagram-friendly summary using Gemini."""

    # Convert claim dicts to ClaimResult objects for the prompt builder
    claim_results = [ClaimResult(**claim) for claim in claims]

    user_prompt = prompts.build_instagram_summary_prompt(
        video_summary=video_summary,
        claims=claim_results,
        user_comment=user_comment,
    )

    instagram_summary = await call_llm(
        settings=settings,
        system_prompt=prompts.INSTAGRAM_SUMMARY_SYSTEM_PROMPT,
        user_prompt=user_prompt,
        model=settings.summary_model,
        temperature=0.7,
    )

    return instagram_summary
