from __future__ import annotations

import asyncio
from asyncio import subprocess as asyncio_subprocess
import base64
import shutil
import time
from pathlib import Path
from uuid import uuid4

import httpx

from ..core.config import Settings
from .exceptions import TranscriptionError
from .llm import call_openrouter_chat
from .video import cleanup_file

SUPPORTED_AUDIO_FORMATS = {"wav", "mp3"}


async def transcribe_video(*, video_path: Path, settings: Settings) -> str:
    """Transcribe the supplied video/audio file using AssemblyAI (preferred) or OpenRouter."""

    if not video_path.exists():
        raise TranscriptionError(f"Video path not found: {video_path}")

    audio_path, audio_format, should_cleanup_audio = await _ensure_audio_file(
        video_path=video_path, settings=settings
    )

    try:
        if settings.assemblyai_api_key:
            return await _transcribe_with_assemblyai(audio_path=audio_path, settings=settings)
        return await _transcribe_with_openrouter(
            audio_path=audio_path, audio_format=audio_format, settings=settings
        )
    finally:
        if should_cleanup_audio:
            await cleanup_file(audio_path)


async def _transcribe_with_assemblyai(*, audio_path: Path, settings: Settings) -> str:
    headers = {"authorization": settings.assemblyai_api_key}
    base_url = settings.assemblyai_base_url.rstrip("/")

    upload_url = f"{base_url}/v2/upload"
    async with httpx.AsyncClient(timeout=settings.request_timeout_seconds) as client:
        with audio_path.open("rb") as handle:
            audio_bytes = await asyncio.to_thread(handle.read)
        response = await client.post(upload_url, headers=headers, content=audio_bytes)
    if response.is_error:
        raise TranscriptionError(
            f"AssemblyAI upload failed: {response.status_code} {response.text[:200]}"
        )
    audio_remote_url = response.json().get("upload_url")
    if not audio_remote_url:
        raise TranscriptionError("AssemblyAI did not return an upload_url")

    transcript_url = f"{base_url}/v2/transcript"
    payload = {
        "audio_url": audio_remote_url,
        "speech_model": settings.assemblyai_speech_model,
    }
    async with httpx.AsyncClient(timeout=settings.request_timeout_seconds) as client:
        response = await client.post(transcript_url, json=payload, headers=headers)
    if response.is_error:
        raise TranscriptionError(
            f"AssemblyAI transcription request failed: {response.status_code} {response.text[:200]}"
        )
    transcript_id = response.json().get("id")
    if not transcript_id:
        raise TranscriptionError("AssemblyAI did not return a transcript id")

    polling_url = f"{transcript_url}/{transcript_id}"
    deadline = time.monotonic() + settings.transcription_max_wait_seconds

    while True:
        async with httpx.AsyncClient(timeout=settings.request_timeout_seconds) as client:
            poll_response = await client.get(polling_url, headers=headers)
        if poll_response.is_error:
            raise TranscriptionError(
                f"AssemblyAI polling failed: {poll_response.status_code} {poll_response.text[:200]}"
            )
        data = poll_response.json()
        status = data.get("status")
        if status == "completed":
            return data.get("text") or ""
        if status == "error":
            raise TranscriptionError(f"AssemblyAI error: {data.get('error', 'unknown error')}")
        if time.monotonic() >= deadline:
            raise TranscriptionError("AssemblyAI transcription timed out")
        await asyncio.sleep(settings.transcription_poll_interval_seconds)


async def _transcribe_with_openrouter(*, audio_path: Path, audio_format: str, settings: Settings) -> str:
    with audio_path.open("rb") as handle:
        audio_bytes = await asyncio.to_thread(handle.read)
    encoded_audio = base64.b64encode(audio_bytes).decode("utf-8")

    user_content = [
        {"type": "text", "text": settings.transcription_user_prompt},
        {
            "type": "input_audio",
            "input_audio": {"data": encoded_audio, "format": audio_format},
        },
    ]

    messages = []
    if settings.transcription_system_prompt:
        messages.append({"role": "system", "content": settings.transcription_system_prompt})
    messages.append({"role": "user", "content": user_content})

    return await call_openrouter_chat(
        settings=settings,
        messages=messages,
        model=settings.transcription_audio_model or settings.openrouter_model,
        temperature=0.0,
    )


async def _ensure_audio_file(*, video_path: Path, settings: Settings) -> tuple[Path, str, bool]:
    suffix = video_path.suffix.lower().lstrip(".")
    if suffix in SUPPORTED_AUDIO_FORMATS:
        return video_path, suffix, False

    ffmpeg_path = shutil.which("ffmpeg")
    if not ffmpeg_path:
        raise TranscriptionError(
            "Audio-capable transcription requires WAV or MP3 input. Install ffmpeg or upload audio directly."
        )

    target_format = settings.transcription_target_format.lower()
    if target_format not in SUPPORTED_AUDIO_FORMATS:
        target_format = "wav"

    destination = settings.storage_path() / f"audio-{uuid4().hex}.{target_format}"
    codec_args = ["-acodec", "pcm_s16le"] if target_format == "wav" else ["-codec:a", "libmp3lame"]
    rate_args = ["-ar", "16000", "-ac", "1"] if target_format == "wav" else ["-ar", "44100", "-ac", "2"]

    process = await asyncio.create_subprocess_exec(
        ffmpeg_path,
        "-y",
        "-i",
        str(video_path),
        "-vn",
        *codec_args,
        *rate_args,
        str(destination),
        stdout=asyncio_subprocess.DEVNULL,
        stderr=asyncio_subprocess.PIPE,
    )
    _, stderr = await process.communicate()
    if process.returncode != 0:
        raise TranscriptionError(
            f"ffmpeg failed to convert audio: {stderr.decode(errors='ignore')[:200]}"
        )

    return destination, target_format, True
