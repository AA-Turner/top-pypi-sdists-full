"""
Type annotations for credentialbroker service type definitions.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_credentialbroker/type_defs/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from types_aiobotocore_credentialbroker.type_defs import CompleteOAuthSessionBindingRequestTypeDef

    data: CompleteOAuthSessionBindingRequestTypeDef = ...
    ```
"""

from __future__ import annotations

import sys
from collections.abc import Mapping, Sequence
from datetime import datetime

from .literals import GrantTypeType, SessionStatusType

if sys.version_info >= (3, 12):
    from typing import NotRequired, TypedDict
else:
    from typing_extensions import NotRequired, TypedDict


__all__ = (
    "CompleteOAuthSessionBindingRequestTypeDef",
    "CompleteOAuthSessionBindingResponseTypeDef",
    "GetApiKeyRequestTypeDef",
    "GetApiKeyResponseTypeDef",
    "GetOAuthTokenRequestTypeDef",
    "GetOAuthTokenResponseTypeDef",
    "ResponseMetadataTypeDef",
    "StartOAuthSessionRequestTypeDef",
    "StartOAuthSessionResponseTypeDef",
)


class CompleteOAuthSessionBindingRequestTypeDef(TypedDict):
    sessionUri: str


class ResponseMetadataTypeDef(TypedDict):
    RequestId: str
    HTTPStatusCode: int
    HTTPHeaders: dict[str, str]
    RetryAttempts: int
    HostId: NotRequired[str]


class GetApiKeyRequestTypeDef(TypedDict):
    credentialProviderArn: str


class GetOAuthTokenRequestTypeDef(TypedDict):
    credentialProviderArn: str
    grantType: GrantTypeType
    scopes: NotRequired[Sequence[str]]
    resources: NotRequired[Sequence[str]]
    audiences: NotRequired[Sequence[str]]
    customParameters: NotRequired[Mapping[str, str]]
    forceAuthentication: NotRequired[bool]
    sessionUri: NotRequired[str]


class StartOAuthSessionRequestTypeDef(TypedDict):
    credentialProviderArn: str
    sessionBindingUrl: str
    scopes: NotRequired[Sequence[str]]
    resources: NotRequired[Sequence[str]]
    audiences: NotRequired[Sequence[str]]
    customParameters: NotRequired[Mapping[str, str]]
    customState: NotRequired[str]


class CompleteOAuthSessionBindingResponseTypeDef(TypedDict):
    sessionUri: str
    ResponseMetadata: ResponseMetadataTypeDef


class GetApiKeyResponseTypeDef(TypedDict):
    apiKey: str
    ResponseMetadata: ResponseMetadataTypeDef


class GetOAuthTokenResponseTypeDef(TypedDict):
    accessToken: str
    expiresAt: datetime
    sessionStatus: SessionStatusType
    ResponseMetadata: ResponseMetadataTypeDef


class StartOAuthSessionResponseTypeDef(TypedDict):
    authorizationUrl: str
    sessionUri: str
    sessionStatus: SessionStatusType
    accessToken: str
    expiresAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef
