"""Generated snake_case vendor response models.  Do not edit by hand."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Literal, Optional, Set, Tuple, Union

from ...models.base import ApiModel, JsonValue

@dataclass
class TwilioMessage(ApiModel):
    sid: Optional[str] = None
    account_sid: Optional[str] = None
    messaging_service_sid: Optional[str] = None
    from_: Optional[str] = None
    to: Optional[str] = None
    body: Optional[str] = None
    status: Optional[str] = None
    direction: Optional[str] = None
    num_segments: Optional[str] = None
    num_media: Optional[str] = None
    price: Optional[JsonValue] = None
    price_unit: Optional[str] = None
    error_code: Optional[JsonValue] = None
    error_message: Optional[str] = None
    api_version: Optional[str] = None
    uri: Optional[str] = None
    date_created: Optional[str] = None
    date_updated: Optional[str] = None
    date_sent: Optional[str] = None
    subresource_uris: Optional[JsonValue] = None
