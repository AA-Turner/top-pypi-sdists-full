"""Generated snake_case vendor response models.  Do not edit by hand."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Literal, Optional, Set, Tuple, Union

from ...models.base import ApiModel, JsonValue

@dataclass
class GoogleAIPart(ApiModel):
    text: Optional[str] = None

@dataclass
class GoogleAIContent(ApiModel):
    role: Optional[str] = None
    parts: Optional[list[GoogleAIPart]] = None

@dataclass
class GoogleAICandidate(ApiModel):
    content: Optional[GoogleAIContent] = None
    finish_reason: Optional[str] = None
    index: Optional[int] = None

@dataclass
class GoogleAIUsage(ApiModel):
    prompt_token_count: Optional[int] = None
    candidates_token_count: Optional[int] = None
    total_token_count: Optional[int] = None

@dataclass
class GoogleAIGenerateContentResponse(ApiModel):
    candidates: Optional[list[GoogleAICandidate]] = None
    usage: Optional[GoogleAIUsage] = None
    model_version: Optional[str] = None

@dataclass
class GoogleAIEmbedding(ApiModel):
    values: Optional[list[float]] = None

@dataclass
class GoogleAIA1CVisionResult(ApiModel):
    value: Optional[float] = None
    raw_text: Optional[str] = None
    status: Optional[str] = None
