"""
Type annotations for cloudextensions service type definitions.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_cloudextensions/type_defs/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from types_aiobotocore_cloudextensions.type_defs import ArraySettingTypeDef

    data: ArraySettingTypeDef = ...
    ```
"""

from __future__ import annotations

import sys
from collections.abc import Mapping, Sequence
from datetime import datetime
from typing import Any, Union

from .literals import AccessModeTypeType, CreateModeTypeType, FormatTypeType, UpdateStrategyType

if sys.version_info >= (3, 12):
    from typing import NotRequired, TypedDict
else:
    from typing_extensions import NotRequired, TypedDict


__all__ = (
    "ArraySettingTypeDef",
    "AuthenticationOutputTypeDef",
    "AuthenticationTypeDef",
    "AuthenticationUnionTypeDef",
    "AwsServiceCapabilityTypeDef",
    "BooleanSettingTypeDef",
    "CapabilityDefinitionTypeDef",
    "CapabilityTypeDef",
    "CreateProfileEntryInputTypeDef",
    "CreateProfileEntryOutputTypeDef",
    "CreateProfileInputTypeDef",
    "CreateProfileOutputTypeDef",
    "DeleteProfileEntryInputTypeDef",
    "DeleteProfileInputTypeDef",
    "EmptyResponseMetadataTypeDef",
    "ExecCapabilityTypeDef",
    "ExtensionConfigurationTypeDef",
    "ExtensionDefaultsOutputTypeDef",
    "ExtensionDefaultsTypeDef",
    "ExtensionDefaultsUnionTypeDef",
    "ExtensionKeyTypeDef",
    "ExtensionSummaryTypeDef",
    "FileSystemCapabilityTypeDef",
    "FloatSettingTypeDef",
    "GetExtensionInputTypeDef",
    "GetExtensionOutputTypeDef",
    "GetProfileEntryInputTypeDef",
    "GetProfileEntryOutputTypeDef",
    "GetProfileInputTypeDef",
    "GetProfileOutputTypeDef",
    "GroupSettingTypeDef",
    "HttpInterfaceDefaultsOutputTypeDef",
    "HttpInterfaceDefaultsTypeDef",
    "HttpInterfaceOptionsOutputTypeDef",
    "HttpInterfaceOptionsTypeDef",
    "HttpInterfaceOptionsUnionTypeDef",
    "IntegerSettingTypeDef",
    "InterfaceDefaultsOutputTypeDef",
    "InterfaceDefaultsTypeDef",
    "InterfaceOptionsOutputTypeDef",
    "InterfaceOptionsTypeDef",
    "InterfaceOptionsUnionTypeDef",
    "InterfaceTypeDef",
    "ListExtensionVersionsInputPaginateTypeDef",
    "ListExtensionVersionsInputTypeDef",
    "ListExtensionVersionsOutputTypeDef",
    "ListExtensionsInputPaginateTypeDef",
    "ListExtensionsInputTypeDef",
    "ListExtensionsOutputTypeDef",
    "ListProfileEntriesInputPaginateTypeDef",
    "ListProfileEntriesInputTypeDef",
    "ListProfileEntriesOutputTypeDef",
    "ListProfilesInputPaginateTypeDef",
    "ListProfilesInputTypeDef",
    "ListProfilesOutputTypeDef",
    "ListTagsForResourceInputTypeDef",
    "ListTagsForResourceOutputTypeDef",
    "PaginatorConfigTypeDef",
    "ProfileEntrySummaryTypeDef",
    "ProfileSummaryTypeDef",
    "ResponseMetadataTypeDef",
    "SecretKeyTypeDef",
    "SettingDefinitionTypeDef",
    "SettingTypeDef",
    "StringSettingTypeDef",
    "TagResourceInputTypeDef",
    "UntagResourceInputTypeDef",
    "UpdateProfileEntryInputTypeDef",
    "UpdateProfileEntryOutputTypeDef",
    "UpdateProfileInputTypeDef",
    "UpdateProfileOutputTypeDef",
    "VersionPolicyTypeDef",
)


class ArraySettingTypeDef(TypedDict):
    itemDefinition: dict[str, Any]
    minLength: NotRequired[int]
    maxLength: NotRequired[int]


class AwsServiceCapabilityTypeDef(TypedDict):
    services: dict[str, list[str]]


class BooleanSettingTypeDef(TypedDict):
    default: NotRequired[bool]


class ExecCapabilityTypeDef(TypedDict):
    command: str
    args: NotRequired[list[str]]
    timeoutInSeconds: NotRequired[int]


class FileSystemCapabilityTypeDef(TypedDict):
    accessMode: AccessModeTypeType
    directory: NotRequired[str]
    paths: NotRequired[list[str]]
    createMode: NotRequired[CreateModeTypeType]


class VersionPolicyTypeDef(TypedDict):
    updateStrategy: NotRequired[UpdateStrategyType]
    versionSelector: NotRequired[str]


class ResponseMetadataTypeDef(TypedDict):
    RequestId: str
    HTTPStatusCode: int
    HTTPHeaders: dict[str, str]
    RetryAttempts: int
    HostId: NotRequired[str]


class DeleteProfileEntryInputTypeDef(TypedDict):
    identifier: str
    profileIdentifier: str


class DeleteProfileInputTypeDef(TypedDict):
    identifier: str


InterfaceTypeDef = TypedDict(
    "InterfaceTypeDef",
    {
        "id": str,
    },
)


class SecretKeyTypeDef(TypedDict):
    literal: NotRequired[str]
    reference: NotRequired[str]


ExtensionSummaryTypeDef = TypedDict(
    "ExtensionSummaryTypeDef",
    {
        "id": str,
        "displayName": str,
        "arn": str,
        "version": str,
        "releasedAt": datetime,
        "overview": NotRequired[str],
        "documentationLink": NotRequired[str],
        "releaseNotes": NotRequired[str],
    },
)
FloatSettingTypeDef = TypedDict(
    "FloatSettingTypeDef",
    {
        "default": NotRequired[float],
        "min": NotRequired[float],
        "max": NotRequired[float],
    },
)


class GetExtensionInputTypeDef(TypedDict):
    identifier: str
    extensionVersion: NotRequired[str]


class GetProfileEntryInputTypeDef(TypedDict):
    identifier: str
    profileIdentifier: str


class GetProfileInputTypeDef(TypedDict):
    identifier: str


IntegerSettingTypeDef = TypedDict(
    "IntegerSettingTypeDef",
    {
        "default": NotRequired[int],
        "min": NotRequired[int],
        "max": NotRequired[int],
    },
)


class PaginatorConfigTypeDef(TypedDict):
    MaxItems: NotRequired[int]
    PageSize: NotRequired[int]
    StartingToken: NotRequired[str]


class ListExtensionVersionsInputTypeDef(TypedDict):
    identifier: str
    versionSelector: NotRequired[str]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListExtensionsInputTypeDef(TypedDict):
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListProfileEntriesInputTypeDef(TypedDict):
    profileIdentifier: str
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListProfilesInputTypeDef(TypedDict):
    name: NotRequired[str]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


ProfileSummaryTypeDef = TypedDict(
    "ProfileSummaryTypeDef",
    {
        "id": str,
        "name": str,
        "arn": str,
        "entryCount": int,
        "createdAt": datetime,
        "updatedAt": datetime,
    },
)


class ListTagsForResourceInputTypeDef(TypedDict):
    resourceArn: str


StringSettingTypeDef = TypedDict(
    "StringSettingTypeDef",
    {
        "default": NotRequired[str],
        "format": NotRequired[FormatTypeType],
        "pattern": NotRequired[str],
        "enum": NotRequired[list[str]],
        "minLength": NotRequired[int],
        "maxLength": NotRequired[int],
    },
)


class TagResourceInputTypeDef(TypedDict):
    resourceArn: str
    tags: Mapping[str, str]


class UntagResourceInputTypeDef(TypedDict):
    resourceArn: str
    tagKeys: Sequence[str]


CapabilityDefinitionTypeDef = TypedDict(
    "CapabilityDefinitionTypeDef",
    {
        "filesystem": NotRequired[FileSystemCapabilityTypeDef],
        "aws": NotRequired[AwsServiceCapabilityTypeDef],
        "exec": NotRequired[ExecCapabilityTypeDef],
    },
)
ProfileEntrySummaryTypeDef = TypedDict(
    "ProfileEntrySummaryTypeDef",
    {
        "id": str,
        "name": str,
        "arn": str,
        "profileId": str,
        "profileName": str,
        "extensionId": str,
        "extensionDisplayName": str,
        "createdAt": datetime,
        "updatedAt": datetime,
        "versionPolicy": NotRequired[VersionPolicyTypeDef],
        "resolvedVersion": NotRequired[str],
        "latestVersion": NotRequired[str],
    },
)


class EmptyResponseMetadataTypeDef(TypedDict):
    ResponseMetadata: ResponseMetadataTypeDef


class ListTagsForResourceOutputTypeDef(TypedDict):
    tags: dict[str, str]
    ResponseMetadata: ResponseMetadataTypeDef


class ExtensionKeyTypeDef(TypedDict):
    accessKeyId: NotRequired[str]
    secretKey: NotRequired[SecretKeyTypeDef]


class ListExtensionVersionsOutputTypeDef(TypedDict):
    items: list[ExtensionSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListExtensionsOutputTypeDef(TypedDict):
    items: list[ExtensionSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListExtensionVersionsInputPaginateTypeDef(TypedDict):
    identifier: str
    versionSelector: NotRequired[str]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListExtensionsInputPaginateTypeDef(TypedDict):
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListProfileEntriesInputPaginateTypeDef(TypedDict):
    profileIdentifier: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListProfilesInputPaginateTypeDef(TypedDict):
    name: NotRequired[str]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListProfilesOutputTypeDef(TypedDict):
    items: list[ProfileSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


CapabilityTypeDef = TypedDict(
    "CapabilityTypeDef",
    {
        "id": str,
        "purpose": str,
        "definition": CapabilityDefinitionTypeDef,
        "required": NotRequired[bool],
    },
)


class ListProfileEntriesOutputTypeDef(TypedDict):
    items: list[ProfileEntrySummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class AuthenticationOutputTypeDef(TypedDict):
    none: NotRequired[bool]
    runtimeCredentials: NotRequired[dict[str, Any]]
    extensionKey: NotRequired[ExtensionKeyTypeDef]


class AuthenticationTypeDef(TypedDict):
    none: NotRequired[bool]
    runtimeCredentials: NotRequired[Mapping[str, Any]]
    extensionKey: NotRequired[ExtensionKeyTypeDef]


class GroupSettingTypeDef(TypedDict):
    settings: list[dict[str, Any]]
    capabilities: NotRequired[list[CapabilityTypeDef]]


class HttpInterfaceDefaultsOutputTypeDef(TypedDict):
    authentication: NotRequired[AuthenticationOutputTypeDef]


class HttpInterfaceOptionsOutputTypeDef(TypedDict):
    authentication: NotRequired[AuthenticationOutputTypeDef]
    basePath: NotRequired[str]


AuthenticationUnionTypeDef = Union[AuthenticationTypeDef, AuthenticationOutputTypeDef]


class HttpInterfaceDefaultsTypeDef(TypedDict):
    authentication: NotRequired[AuthenticationTypeDef]


SettingDefinitionTypeDef = TypedDict(
    "SettingDefinitionTypeDef",
    {
        "string": NotRequired[StringSettingTypeDef],
        "integer": NotRequired[IntegerSettingTypeDef],
        "float": NotRequired[FloatSettingTypeDef],
        "boolean": NotRequired[BooleanSettingTypeDef],
        "array": NotRequired[ArraySettingTypeDef],
        "group": NotRequired[GroupSettingTypeDef],
    },
)


class InterfaceDefaultsOutputTypeDef(TypedDict):
    http: NotRequired[HttpInterfaceDefaultsOutputTypeDef]


class InterfaceOptionsOutputTypeDef(TypedDict):
    http: NotRequired[HttpInterfaceOptionsOutputTypeDef]


class HttpInterfaceOptionsTypeDef(TypedDict):
    authentication: NotRequired[AuthenticationUnionTypeDef]
    basePath: NotRequired[str]


class InterfaceDefaultsTypeDef(TypedDict):
    http: NotRequired[HttpInterfaceDefaultsTypeDef]


SettingTypeDef = TypedDict(
    "SettingTypeDef",
    {
        "id": str,
        "displayName": str,
        "description": str,
        "definition": SettingDefinitionTypeDef,
        "required": NotRequired[bool],
        "activeWhen": NotRequired[str],
    },
)


class ExtensionDefaultsOutputTypeDef(TypedDict):
    executionRole: NotRequired[str]
    interfaceDefaults: NotRequired[InterfaceDefaultsOutputTypeDef]


HttpInterfaceOptionsUnionTypeDef = Union[
    HttpInterfaceOptionsTypeDef, HttpInterfaceOptionsOutputTypeDef
]


class ExtensionDefaultsTypeDef(TypedDict):
    executionRole: NotRequired[str]
    interfaceDefaults: NotRequired[InterfaceDefaultsTypeDef]


class ExtensionConfigurationTypeDef(TypedDict):
    settings: NotRequired[list[SettingTypeDef]]
    capabilities: NotRequired[list[CapabilityTypeDef]]
    interfaces: NotRequired[list[InterfaceTypeDef]]


CreateProfileEntryOutputTypeDef = TypedDict(
    "CreateProfileEntryOutputTypeDef",
    {
        "id": str,
        "name": str,
        "arn": str,
        "profileId": str,
        "profileName": str,
        "extensionId": str,
        "extensionDisplayName": str,
        "versionPolicy": VersionPolicyTypeDef,
        "resolvedVersion": str,
        "latestVersion": str,
        "createdAt": datetime,
        "updatedAt": datetime,
        "executionRole": str,
        "description": str,
        "effectiveSettings": dict[str, Any],
        "approvedCapabilities": dict[str, CapabilityDefinitionTypeDef],
        "inherited": ExtensionDefaultsOutputTypeDef,
        "interfaces": dict[str, InterfaceOptionsOutputTypeDef],
        "ResponseMetadata": ResponseMetadataTypeDef,
    },
)
CreateProfileOutputTypeDef = TypedDict(
    "CreateProfileOutputTypeDef",
    {
        "id": str,
        "name": str,
        "arn": str,
        "entryCount": int,
        "createdAt": datetime,
        "updatedAt": datetime,
        "description": str,
        "extensionDefaults": ExtensionDefaultsOutputTypeDef,
        "ResponseMetadata": ResponseMetadataTypeDef,
    },
)
GetProfileEntryOutputTypeDef = TypedDict(
    "GetProfileEntryOutputTypeDef",
    {
        "id": str,
        "name": str,
        "arn": str,
        "profileId": str,
        "profileName": str,
        "extensionId": str,
        "extensionDisplayName": str,
        "versionPolicy": VersionPolicyTypeDef,
        "resolvedVersion": str,
        "latestVersion": str,
        "createdAt": datetime,
        "updatedAt": datetime,
        "executionRole": str,
        "description": str,
        "effectiveSettings": dict[str, Any],
        "approvedCapabilities": dict[str, CapabilityDefinitionTypeDef],
        "inherited": ExtensionDefaultsOutputTypeDef,
        "interfaces": dict[str, InterfaceOptionsOutputTypeDef],
        "ResponseMetadata": ResponseMetadataTypeDef,
    },
)
GetProfileOutputTypeDef = TypedDict(
    "GetProfileOutputTypeDef",
    {
        "id": str,
        "name": str,
        "arn": str,
        "entryCount": int,
        "createdAt": datetime,
        "updatedAt": datetime,
        "description": str,
        "extensionDefaults": ExtensionDefaultsOutputTypeDef,
        "ResponseMetadata": ResponseMetadataTypeDef,
    },
)
UpdateProfileEntryOutputTypeDef = TypedDict(
    "UpdateProfileEntryOutputTypeDef",
    {
        "id": str,
        "name": str,
        "arn": str,
        "profileId": str,
        "profileName": str,
        "extensionId": str,
        "extensionDisplayName": str,
        "versionPolicy": VersionPolicyTypeDef,
        "resolvedVersion": str,
        "latestVersion": str,
        "createdAt": datetime,
        "updatedAt": datetime,
        "executionRole": str,
        "description": str,
        "effectiveSettings": dict[str, Any],
        "approvedCapabilities": dict[str, CapabilityDefinitionTypeDef],
        "inherited": ExtensionDefaultsOutputTypeDef,
        "interfaces": dict[str, InterfaceOptionsOutputTypeDef],
        "ResponseMetadata": ResponseMetadataTypeDef,
    },
)
UpdateProfileOutputTypeDef = TypedDict(
    "UpdateProfileOutputTypeDef",
    {
        "id": str,
        "name": str,
        "arn": str,
        "entryCount": int,
        "createdAt": datetime,
        "updatedAt": datetime,
        "description": str,
        "extensionDefaults": ExtensionDefaultsOutputTypeDef,
        "ResponseMetadata": ResponseMetadataTypeDef,
    },
)


class InterfaceOptionsTypeDef(TypedDict):
    http: NotRequired[HttpInterfaceOptionsUnionTypeDef]


ExtensionDefaultsUnionTypeDef = Union[ExtensionDefaultsTypeDef, ExtensionDefaultsOutputTypeDef]
GetExtensionOutputTypeDef = TypedDict(
    "GetExtensionOutputTypeDef",
    {
        "id": str,
        "displayName": str,
        "arn": str,
        "version": str,
        "overview": str,
        "documentationLink": str,
        "releaseNotes": str,
        "releasedAt": datetime,
        "description": str,
        "configuration": ExtensionConfigurationTypeDef,
        "ResponseMetadata": ResponseMetadataTypeDef,
    },
)
InterfaceOptionsUnionTypeDef = Union[InterfaceOptionsTypeDef, InterfaceOptionsOutputTypeDef]


class CreateProfileInputTypeDef(TypedDict):
    name: str
    clientToken: NotRequired[str]
    description: NotRequired[str]
    extensionDefaults: NotRequired[ExtensionDefaultsUnionTypeDef]
    tags: NotRequired[Mapping[str, str]]


class UpdateProfileInputTypeDef(TypedDict):
    identifier: str
    name: NotRequired[str]
    description: NotRequired[str]
    extensionDefaults: NotRequired[ExtensionDefaultsUnionTypeDef]


class CreateProfileEntryInputTypeDef(TypedDict):
    profileIdentifier: str
    extensionIdentifier: str
    clientToken: NotRequired[str]
    name: NotRequired[str]
    description: NotRequired[str]
    interfaces: NotRequired[Mapping[str, InterfaceOptionsUnionTypeDef]]
    executionRole: NotRequired[str]
    versionPolicy: NotRequired[VersionPolicyTypeDef]
    settings: NotRequired[Mapping[str, Any]]
    approve: NotRequired[Sequence[str]]
    tags: NotRequired[Mapping[str, str]]


class UpdateProfileEntryInputTypeDef(TypedDict):
    identifier: str
    profileIdentifier: str
    name: NotRequired[str]
    description: NotRequired[str]
    interfaces: NotRequired[Mapping[str, InterfaceOptionsUnionTypeDef]]
    executionRole: NotRequired[str]
    versionPolicy: NotRequired[VersionPolicyTypeDef]
    settings: NotRequired[Mapping[str, Any]]
    approve: NotRequired[Sequence[str]]
