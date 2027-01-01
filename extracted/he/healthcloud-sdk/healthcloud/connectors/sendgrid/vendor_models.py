"""Generated snake_case vendor response models.  Do not edit by hand."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Literal, Optional, Set, Tuple, Union

from ...models.base import ApiModel, JsonValue

@dataclass
class SendGridSendResult(ApiModel):
    message_id: Optional[str] = None
    status_code: int = None

@dataclass
class SendGridTemplate(ApiModel):
    id: Optional[str] = None
    name: Optional[str] = None
    generation: Optional[str] = None
    updated_at: Optional[str] = None
