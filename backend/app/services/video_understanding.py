from __future__ import annotations

import asyncio
import base64
from pathlib import Path

from ..core.config import Settings
from .exceptions import ServiceError
from .llm import call_openrouter_chat


async def understand_video(*, video_path: Path, settings: Settings) -> str:
    """Use Gemini 2.5 Flash to understand video content (visual + audio)."""

    import logging
    logger = logging.getLogger(__name__)

    if not video_path.exists():
        raise ServiceError(f"Video path not found: {video_path}")

    # Read and encode the entire video file
    with video_path.open("rb") as f:
        video_bytes = await asyncio.to_thread(f.read)
        encoded_video = base64.b64encode(video_bytes).decode("utf-8")

    logger.info(f"Video file size: {len(video_bytes)} bytes, base64 size: {len(encoded_video)} chars")

    # Detect video format from file extension
    video_format = video_path.suffix.lower().lstrip(".")
    if video_format not in ["mp4", "avi", "mov", "webm", "mkv"]:
        video_format = "mp4"  # Default to mp4

    logger.info(f"Video format: {video_format}")

    # Build message with video input using OpenRouter's data URL format for Gemini
    # Construct a data URL for the base64-encoded video
    video_data_url = f"data:video/{video_format};base64,{encoded_video}"

    content = [
        {
            "type": "text",
            "text": (
                "Analyze this video thoroughly, including BOTH the visual content AND the audio/speech. "
                "Provide a DETAILED summary of:\n"
                "1. What is happening in the video (actions, scenes, visuals)\n"
                "2. TRANSCRIBE what the person/people are SAYING in the audio - word for word if possible\n"
                "3. Any specific facts, claims, or statistics MENTIONED in the speech\n"
                "4. The context and setting of the video\n"
                "5. Any visual elements, products, or demonstrations shown\n"
                "6. Any text or graphics displayed on screen\n\n"
                "IMPORTANT: Pay special attention to the AUDIO. Transcribe what is being said.\n"
                "Be thorough and specific. Include direct quotes from the audio."
            ),
        },
        {
            "type": "image_url",
            "image_url": {
                "url": video_data_url,
            },
        },
    ]

    messages = [{"role": "user", "content": content}]

    logger.info(f"Calling Gemini model for video analysis: {settings.summary_model}")

    # Call Gemini with video input
    summary = await call_openrouter_chat(
        settings=settings,
        messages=messages,
        model=settings.summary_model,  # Use Gemini 2.5 Flash
        temperature=0.3,
    )

    logger.info(f"Gemini response received ({len(summary)} chars)")
    logger.info(f"First 500 chars of response: {summary[:500]}")

    return summary
