"""What on Instagram a message is about: a comment on a publication, or a story."""
from __future__ import annotations

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field


class InstagramCommentContext(BaseModel):
    comment_id: str
    media_id: str
    publication_id: Optional[str] = Field(default=None)
    text: str
    username: Optional[str] = Field(default=None)
    permalink: Optional[str] = Field(default=None)
    commented_at: Optional[datetime] = Field(default=None)


class InstagramStoryContext(BaseModel):
    id: Optional[str] = Field(default=None)
    url: Optional[str] = Field(default=None)
    kind: Literal["reply", "mention"]
