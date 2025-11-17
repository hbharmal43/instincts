from __future__ import annotations

from typing import Literal, Sequence

from pydantic import BaseModel, Field, HttpUrl
from pydantic.config import ConfigDict


class AnalyzeVideoRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True, extra="ignore")

    video_url: HttpUrl | None = Field(default=None, alias="videoUrl")
    upload_id: str | None = Field(default=None, alias="uploadId")


class Source(BaseModel):
    title: str
    url: HttpUrl | str
    snippet: str


class SearchResult(Source):
    pass


class ClaimCandidate(BaseModel):
    text: str


VerdictLiteral = Literal["true", "misleading", "false", "uncertain"]


class ClaimResult(ClaimCandidate):
    verdict: VerdictLiteral
    explanation: str
    sources: Sequence[Source]


class AnalyzeVideoResponse(BaseModel):
    status: str = "ok"
    video_summary: str
    claims: Sequence[ClaimResult]
    raw_transcript: str
    instagram_reply: str | None = None


class ErrorResponse(BaseModel):
    status: str = "error"
    detail: str
