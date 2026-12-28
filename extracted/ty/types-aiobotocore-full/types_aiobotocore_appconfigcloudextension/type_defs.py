"""
Type annotations for appconfigcloudextension service type definitions.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appconfigcloudextension/type_defs/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from types_aiobotocore_appconfigcloudextension.type_defs import FlagAttributeValueTypeDef

    data: FlagAttributeValueTypeDef = ...
    ```
"""

from __future__ import annotations

import sys
from collections.abc import Mapping

if sys.version_info >= (3, 12):
    from typing import NotRequired, TypedDict
else:
    from typing_extensions import NotRequired, TypedDict


__all__ = (
    "FlagAttributeValueTypeDef",
    "GetConfigurationRequestTypeDef",
    "GetConfigurationResponseTypeDef",
    "GetFlagRequestTypeDef",
    "GetFlagResponseTypeDef",
    "ResponseMetadataTypeDef",
)


class FlagAttributeValueTypeDef(TypedDict):
    string: NotRequired[str]
    number: NotRequired[float]
    boolean: NotRequired[bool]
    stringList: NotRequired[list[str]]
    numberList: NotRequired[list[float]]


class GetConfigurationRequestTypeDef(TypedDict):
    application: str
    environment: str
    configuration: str


class ResponseMetadataTypeDef(TypedDict):
    RequestId: str
    HTTPStatusCode: int
    HTTPHeaders: dict[str, str]
    RetryAttempts: int
    HostId: NotRequired[str]


class GetFlagRequestTypeDef(TypedDict):
    application: str
    environment: str
    configuration: str
    flag: str
    context: NotRequired[Mapping[str, str]]


class GetConfigurationResponseTypeDef(TypedDict):
    content: bytes
    contentType: str
    revision: str
    versionLabel: str
    ResponseMetadata: ResponseMetadataTypeDef


class GetFlagResponseTypeDef(TypedDict):
    enabled: bool
    variant: str
    attributes: dict[str, FlagAttributeValueTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
