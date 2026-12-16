"""
Type annotations for coda-access service type definitions.

[Documentation](https://youtype.github.io/types_boto3_docs/types_boto3_coda_access/type_defs/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from types_boto3_coda_access.type_defs import ProvidedContextTypeDef

    data: ProvidedContextTypeDef = ...
    ```
"""

from __future__ import annotations

import sys
from datetime import datetime

if sys.version_info >= (3, 12):
    from typing import NotRequired, TypedDict
else:
    from typing_extensions import NotRequired, TypedDict


__all__ = (
    "GrantContextTypeDef",
    "IssueGrantContextInputTypeDef",
    "IssueGrantContextOutputTypeDef",
    "ProvidedContextTypeDef",
    "ResponseMetadataTypeDef",
)


class ProvidedContextTypeDef(TypedDict):
    ProviderArn: str
    ContextAssertion: str


class IssueGrantContextInputTypeDef(TypedDict):
    AccessGroupArn: str
    CapabilityGrantArn: str


class ResponseMetadataTypeDef(TypedDict):
    RequestId: str
    HTTPStatusCode: int
    HTTPHeaders: dict[str, str]
    RetryAttempts: int
    HostId: NotRequired[str]


class GrantContextTypeDef(TypedDict):
    RoleArn: str
    ProvidedContext: ProvidedContextTypeDef
    ExpiresAt: datetime
    RequestId: str


class IssueGrantContextOutputTypeDef(TypedDict):
    GrantContext: GrantContextTypeDef
    ResponseMetadata: ResponseMetadataTypeDef
