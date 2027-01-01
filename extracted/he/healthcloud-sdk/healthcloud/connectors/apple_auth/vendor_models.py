"""Generated snake_case vendor response models.  Do not edit by hand."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Literal, Optional, Set, Tuple, Union

from ...models.base import ApiModel, JsonValue

@dataclass
class AppleTokenResponse(ApiModel):
    access_token: Optional[str] = None
    expires_in: Optional[int] = None
    id_token: Optional[str] = None
    refresh_token: Optional[str] = None
    token_type: Optional[str] = None

@dataclass
class AppleIdTokenClaims(ApiModel):
    iss: Optional[str] = None
    sub: Optional[str] = None
    aud: Optional[str] = None
    iat: Optional[int] = None
    exp: Optional[int] = None
    email: Optional[str] = None
    email_verified: Optional[JsonValue] = None
    is_private_email: Optional[JsonValue] = None
    auth_time: Optional[int] = None
    nonce_supported: Optional[bool] = None
