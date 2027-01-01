"""Generated snake_case vendor response models.  Do not edit by hand."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Literal, Optional, Set, Tuple, Union

from ...models.base import ApiModel, JsonValue

@dataclass
class ZusToken(ApiModel):
    access_token: Optional[str] = None
    token_type: Optional[str] = None
    expires_in: Optional[str] = None
    scope: Optional[str] = None
    refresh_token: Optional[str] = None

@dataclass
class ZusPatient(ApiModel):
    id: Optional[str] = None
    active: Optional[bool] = None
    gender: Optional[str] = None
    birth_date: Optional[str] = None
    family: Optional[str] = None
    given: Optional[list[JsonValue]] = None
    identifier: Optional[list[JsonValue]] = None
    telecom: Optional[list[JsonValue]] = None
    address: Optional[list[JsonValue]] = None

@dataclass
class ZusUploadResult(ApiModel):
    id: Optional[str] = None
    type: Optional[str] = None
    status: Optional[str] = None
