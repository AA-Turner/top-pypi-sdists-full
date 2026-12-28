"""
Type annotations for cloudextensions service Client.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_cloudextensions/client/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session
    from types_aiobotocore_cloudextensions.client import CloudExtensionsClient

    session = get_session()
    async with session.create_client("cloudextensions") as client:
        client: CloudExtensionsClient
    ```
"""

from __future__ import annotations

import sys
from collections.abc import Mapping
from types import TracebackType
from typing import Any, overload

from aiobotocore.client import AioBaseClient
from botocore.client import ClientMeta
from botocore.errorfactory import BaseClientExceptions
from botocore.exceptions import ClientError as BotocoreClientError

from .paginator import (
    ListExtensionsPaginator,
    ListExtensionVersionsPaginator,
    ListProfileEntriesPaginator,
    ListProfilesPaginator,
)
from .type_defs import (
    CreateProfileEntryInputTypeDef,
    CreateProfileEntryOutputTypeDef,
    CreateProfileInputTypeDef,
    CreateProfileOutputTypeDef,
    DeleteProfileEntryInputTypeDef,
    DeleteProfileInputTypeDef,
    EmptyResponseMetadataTypeDef,
    GetExtensionInputTypeDef,
    GetExtensionOutputTypeDef,
    GetProfileEntryInputTypeDef,
    GetProfileEntryOutputTypeDef,
    GetProfileInputTypeDef,
    GetProfileOutputTypeDef,
    ListExtensionsInputTypeDef,
    ListExtensionsOutputTypeDef,
    ListExtensionVersionsInputTypeDef,
    ListExtensionVersionsOutputTypeDef,
    ListProfileEntriesInputTypeDef,
    ListProfileEntriesOutputTypeDef,
    ListProfilesInputTypeDef,
    ListProfilesOutputTypeDef,
    ListTagsForResourceInputTypeDef,
    ListTagsForResourceOutputTypeDef,
    TagResourceInputTypeDef,
    UntagResourceInputTypeDef,
    UpdateProfileEntryInputTypeDef,
    UpdateProfileEntryOutputTypeDef,
    UpdateProfileInputTypeDef,
    UpdateProfileOutputTypeDef,
)

if sys.version_info >= (3, 12):
    from typing import Literal, Self, Unpack
else:
    from typing_extensions import Literal, Self, Unpack


__all__ = ("CloudExtensionsClient",)


class Exceptions(BaseClientExceptions):
    AccessDeniedException: type[BotocoreClientError]
    ClientError: type[BotocoreClientError]
    ConflictException: type[BotocoreClientError]
    InternalServerException: type[BotocoreClientError]
    ResourceNotFoundException: type[BotocoreClientError]
    ServiceQuotaExceededException: type[BotocoreClientError]
    ThrottlingException: type[BotocoreClientError]
    ValidationException: type[BotocoreClientError]


class CloudExtensionsClient(AioBaseClient):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudextensions.html#CloudExtensions.Client)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_cloudextensions/client/)
    """

    meta: ClientMeta

    @property
    def exceptions(self) -> Exceptions:
        """
        CloudExtensionsClient exceptions.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudextensions.html#CloudExtensions.Client)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_cloudextensions/client/#exceptions)
        """

    def can_paginate(self, operation_name: str) -> bool:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudextensions/client/can_paginate.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_cloudextensions/client/#can_paginate)
        """

    async def generate_presigned_url(
        self,
        ClientMethod: str,
        Params: Mapping[str, Any] = ...,
        ExpiresIn: int = 3600,
        HttpMethod: str = ...,
    ) -> str:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudextensions/client/generate_presigned_url.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_cloudextensions/client/#generate_presigned_url)
        """

    async def create_profile(
        self, **kwargs: Unpack[CreateProfileInputTypeDef]
    ) -> CreateProfileOutputTypeDef:
        """
        Creates a new profile.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudextensions/client/create_profile.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_cloudextensions/client/#create_profile)
        """

    async def create_profile_entry(
        self, **kwargs: Unpack[CreateProfileEntryInputTypeDef]
    ) -> CreateProfileEntryOutputTypeDef:
        """
        Creates a profile entry that binds an extension to a profile.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudextensions/client/create_profile_entry.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_cloudextensions/client/#create_profile_entry)
        """

    async def delete_profile(
        self, **kwargs: Unpack[DeleteProfileInputTypeDef]
    ) -> EmptyResponseMetadataTypeDef:
        """
        Deletes a profile and its profile entries.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudextensions/client/delete_profile.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_cloudextensions/client/#delete_profile)
        """

    async def delete_profile_entry(
        self, **kwargs: Unpack[DeleteProfileEntryInputTypeDef]
    ) -> EmptyResponseMetadataTypeDef:
        """
        Removes a profile entry, unbinding the extension from the profile.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudextensions/client/delete_profile_entry.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_cloudextensions/client/#delete_profile_entry)
        """

    async def get_extension(
        self, **kwargs: Unpack[GetExtensionInputTypeDef]
    ) -> GetExtensionOutputTypeDef:
        """
        Retrieves a released extension by its id.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudextensions/client/get_extension.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_cloudextensions/client/#get_extension)
        """

    async def get_profile(
        self, **kwargs: Unpack[GetProfileInputTypeDef]
    ) -> GetProfileOutputTypeDef:
        """
        Retrieves a profile by its identifier (id or name).

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudextensions/client/get_profile.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_cloudextensions/client/#get_profile)
        """

    async def get_profile_entry(
        self, **kwargs: Unpack[GetProfileEntryInputTypeDef]
    ) -> GetProfileEntryOutputTypeDef:
        """
        Retrieves a profile entry by its profile identifier and entry identifier.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudextensions/client/get_profile_entry.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_cloudextensions/client/#get_profile_entry)
        """

    async def list_extension_versions(
        self, **kwargs: Unpack[ListExtensionVersionsInputTypeDef]
    ) -> ListExtensionVersionsOutputTypeDef:
        """
        Lists the released versions of an extension, newest first, optionally filtered
        by a version selector.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudextensions/client/list_extension_versions.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_cloudextensions/client/#list_extension_versions)
        """

    async def list_extensions(
        self, **kwargs: Unpack[ListExtensionsInputTypeDef]
    ) -> ListExtensionsOutputTypeDef:
        """
        Lists released extensions.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudextensions/client/list_extensions.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_cloudextensions/client/#list_extensions)
        """

    async def list_profile_entries(
        self, **kwargs: Unpack[ListProfileEntriesInputTypeDef]
    ) -> ListProfileEntriesOutputTypeDef:
        """
        Lists profile entries for a given profile.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudextensions/client/list_profile_entries.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_cloudextensions/client/#list_profile_entries)
        """

    async def list_profiles(
        self, **kwargs: Unpack[ListProfilesInputTypeDef]
    ) -> ListProfilesOutputTypeDef:
        """
        Lists profiles in the account, optionally filtered by name.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudextensions/client/list_profiles.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_cloudextensions/client/#list_profiles)
        """

    async def list_tags_for_resource(
        self, **kwargs: Unpack[ListTagsForResourceInputTypeDef]
    ) -> ListTagsForResourceOutputTypeDef:
        """
        Lists the tags on a profile or profile entry.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudextensions/client/list_tags_for_resource.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_cloudextensions/client/#list_tags_for_resource)
        """

    async def tag_resource(self, **kwargs: Unpack[TagResourceInputTypeDef]) -> dict[str, Any]:
        """
        Adds tags to a profile or profile entry.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudextensions/client/tag_resource.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_cloudextensions/client/#tag_resource)
        """

    async def untag_resource(self, **kwargs: Unpack[UntagResourceInputTypeDef]) -> dict[str, Any]:
        """
        Removes tags from a profile or profile entry.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudextensions/client/untag_resource.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_cloudextensions/client/#untag_resource)
        """

    async def update_profile(
        self, **kwargs: Unpack[UpdateProfileInputTypeDef]
    ) -> UpdateProfileOutputTypeDef:
        """
        Updates a profile's mutable properties.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudextensions/client/update_profile.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_cloudextensions/client/#update_profile)
        """

    async def update_profile_entry(
        self, **kwargs: Unpack[UpdateProfileEntryInputTypeDef]
    ) -> UpdateProfileEntryOutputTypeDef:
        """
        Updates a profile entry's configuration.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudextensions/client/update_profile_entry.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_cloudextensions/client/#update_profile_entry)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_extension_versions"]
    ) -> ListExtensionVersionsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudextensions/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_cloudextensions/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_extensions"]
    ) -> ListExtensionsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudextensions/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_cloudextensions/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_profile_entries"]
    ) -> ListProfileEntriesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudextensions/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_cloudextensions/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_profiles"]
    ) -> ListProfilesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudextensions/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_cloudextensions/client/#get_paginator)
        """

    async def __aenter__(self) -> Self:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudextensions.html#CloudExtensions.Client)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_cloudextensions/client/)
        """

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudextensions.html#CloudExtensions.Client)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_cloudextensions/client/)
        """
