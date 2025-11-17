from __future__ import annotations

import asyncio
import mimetypes
from pathlib import Path
from typing import Tuple
from uuid import uuid4

import aiofiles
import httpx
from fastapi import UploadFile

from ..core.config import Settings


async def save_upload_to_disk(*, upload: UploadFile, settings: Settings) -> Path:
    """Persist an uploaded file to the storage directory."""

    storage_dir = settings.storage_path()
    suffix = Path(upload.filename or "uploaded.bin").suffix or mimetypes.guess_extension(upload.content_type or "") or ".bin"
    destination = storage_dir / f"upload-{uuid4().hex}{suffix}"

    async with aiofiles.open(destination, "wb") as buffer:
        while chunk := await upload.read(1024 * 1024):
            await buffer.write(chunk)

    await upload.close()
    return destination


async def download_video_from_url(*, video_url: str, settings: Settings) -> Path:
    """Download the remote video to a temporary file and return its path."""

    storage_dir = settings.storage_path()
    suffix = Path(video_url).suffix or ".mp4"
    destination = storage_dir / f"remote-{uuid4().hex}{suffix}"

    async with httpx.AsyncClient(timeout=settings.request_timeout_seconds) as client:
        async with client.stream("GET", video_url, timeout=settings.request_timeout_seconds) as response:
            response.raise_for_status()
            async with aiofiles.open(destination, "wb") as output:
                async for chunk in response.aiter_bytes(chunk_size=1024 * 1024):
                    await output.write(chunk)

    return destination


async def resolve_video_file(
    *, video_url: str | None, upload: UploadFile | None, settings: Settings
) -> Tuple[Path, bool]:
    """Return a tuple of (path, should_cleanup)."""

    if upload is not None:
        path = await save_upload_to_disk(upload=upload, settings=settings)
        return path, True

    if video_url:
        path = await download_video_from_url(video_url=video_url, settings=settings)
        return path, True

    raise ValueError("Provide either an uploaded file or a video URL")


async def cleanup_file(path: Path) -> None:
    """Remove the temporary file if it exists."""

    def _remove() -> None:
        try:
            path.unlink(missing_ok=True)
        except PermissionError:
            pass

    await asyncio.to_thread(_remove)
