"""Generated snake_case vendor response models.  Do not edit by hand."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Literal, Optional, Set, Tuple, Union

from ...models.base import ApiModel, JsonValue

@dataclass
class GooglePlace(ApiModel):
    id: Optional[str] = None
    display_name: Optional[str] = None
    formatted_address: Optional[str] = None
    types: list[str] = field(default_factory=list)
    rating: Optional[float] = None
    price_level: Optional[str] = None
    website_uri: Optional[str] = None
    international_phone_number: Optional[str] = None
