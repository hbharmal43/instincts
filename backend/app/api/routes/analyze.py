from __future__ import annotations

import json

from fastapi import APIRouter, File, Form, HTTPException, Request, UploadFile, status

from ...core.config import get_settings
from ...schemas.analyze import AnalyzeVideoRequest, AnalyzeVideoResponse, ErrorResponse
from ...services import fact_check
from ...services.exceptions import ServiceError

router = APIRouter(tags=["analysis"])


@router.post(
    "/analyze-video",
    response_model=AnalyzeVideoResponse,
    responses={status.HTTP_400_BAD_REQUEST: {"model": ErrorResponse}},
)
async def analyze_video_endpoint(
    request: Request,
    video_url: str | None = Form(default=None),
    upload: UploadFile | None = File(default=None),
    comment: str | None = Form(default=None),
):
    settings = get_settings()

    body_data: dict | None = None
    content_type = request.headers.get("content-type", "")
    if content_type.startswith("application/json"):
        body_data = await request.json()

    payload = AnalyzeVideoRequest(**body_data) if body_data else None
    resolved_video_url = payload.video_url if payload else video_url

    if not resolved_video_url and upload is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Provide either a video URL or upload a file",
        )

    try:
        result = await fact_check.run_fact_check(
            video_url=str(resolved_video_url) if resolved_video_url else None,
            upload=upload,
            upload_id=payload.upload_id if payload else None,
            settings=settings,
            user_comment=comment,
        )
    except ServiceError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc

    return result
