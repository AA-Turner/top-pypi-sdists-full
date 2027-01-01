"""Generated snake_case vendor response models.  Do not edit by hand."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Literal, Optional, Set, Tuple, Union

from ...models.base import ApiModel, JsonValue

@dataclass
class ScrapflyResult(ApiModel):
    content: Optional[str] = None
    status_code: Optional[JsonValue] = None
    reason: Optional[str] = None
    success: Optional[bool] = None
    url: Optional[str] = None
    format: Optional[str] = None
    content_type: Optional[str] = None
    duration: Optional[JsonValue] = None

@dataclass
class ScrapflyScrapeResponse(ApiModel):
    uuid: Optional[str] = None
    result: Optional[ScrapflyResult] = None
    config: Optional[JsonValue] = None
    context: Optional[JsonValue] = None
