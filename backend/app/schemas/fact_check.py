from __future__ import annotations

from typing import Any, Sequence

from pydantic import BaseModel

from .analyze import ClaimResult


class FactCheckCreate(BaseModel):
    video_url: str | None
    video_summary: str
    raw_transcript: str
    claims: Sequence[ClaimResult]

    def model_dump_db(self) -> dict[str, Any]:
        return {
            "video_url": self.video_url,
            "video_summary": self.video_summary,
            "raw_transcript": self.raw_transcript,
            "claims": [claim.model_dump() for claim in self.claims],
        }
