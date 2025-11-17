from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import Column, JSON
from sqlmodel import Field, SQLModel


class FactCheck(SQLModel, table=True):
    __tablename__ = "fact_checks"

    id: UUID = Field(default_factory=uuid4, primary_key=True, nullable=False)
    created_at: datetime = Field(default_factory=datetime.utcnow, nullable=False)
    video_url: str | None = Field(default=None, index=True)
    video_summary: str
    raw_transcript: str
    claims: Any = Field(sa_column=Column(JSON, nullable=False))
