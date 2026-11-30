"""
Type annotations for cloudextensions service Client.

[Documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudextensions/client/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from boto3.session import Session
    from types_boto3_cloudextensions.client import CloudExtensionsClient

    session = Session()
    client: CloudExtensionsClient = session.client("cloudextensions")
    ```
"""

from __future__ import annotations

import sys
from collections.abc import Mapping
from typing import Any, overload

from botocore.client import BaseClient, ClientMeta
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
    from typing import Literal, Unpack
else:
    from typing_extensions import Literal, Unpack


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


class CloudExtensionsClient(BaseClient):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudextensions.html#CloudExtensions.Client)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudextensions/client/)
    """

    meta: ClientMeta

    @property
    def exceptions(self) -> Exceptions:
        """
        CloudExtensionsClient exceptions.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudextensions.html#CloudExtensions.Client)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudextensions/client/#exceptions)
        """

    def can_paginate(self, operation_name: str) -> bool:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudextensions/client/can_paginate.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudextensions/client/#can_paginate)
        """

    def generate_presigned_url(
        self,
        ClientMethod: str,
        Params: Mapping[str, Any] = ...,
        ExpiresIn: int = 3600,
        HttpMethod: str = ...,
    ) -> str:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudextensions/client/generate_presigned_url.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudextensions/client/#generate_presigned_url)
        """

    def create_profile(
        self, **kwargs: Unpack[CreateProfileInputTypeDef]
    ) -> CreateProfileOutputTypeDef:
        """
        Creates a new profile.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudextensions/client/create_profile.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudextensions/client/#create_profile)
        """

    def create_profile_entry(
        self, **kwargs: Unpack[CreateProfileEntryInputTypeDef]
    ) -> CreateProfileEntryOutputTypeDef:
        """
        Creates a profile entry that binds an extension to a profile.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudextensions/client/create_profile_entry.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudextensions/client/#create_profile_entry)
        """

    def delete_profile(
        self, **kwargs: Unpack[DeleteProfileInputTypeDef]
    ) -> EmptyResponseMetadataTypeDef:
        """
        Deletes a profile and its profile entries.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudextensions/client/delete_profile.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudextensions/client/#delete_profile)
        """

    def delete_profile_entry(
        self, **kwargs: Unpack[DeleteProfileEntryInputTypeDef]
    ) -> EmptyResponseMetadataTypeDef:
        """
        Removes a profile entry, unbinding the extension from the profile.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudextensions/client/delete_profile_entry.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudextensions/client/#delete_profile_entry)
        """

    def get_extension(
        self, **kwargs: Unpack[GetExtensionInputTypeDef]
    ) -> GetExtensionOutputTypeDef:
        """
        Retrieves a released extension by its id.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudextensions/client/get_extension.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudextensions/client/#get_extension)
        """

    def get_profile(self, **kwargs: Unpack[GetProfileInputTypeDef]) -> GetProfileOutputTypeDef:
        """
        Retrieves a profile by its identifier (id or name).

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudextensions/client/get_profile.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudextensions/client/#get_profile)
        """

    def get_profile_entry(
        self, **kwargs: Unpack[GetProfileEntryInputTypeDef]
    ) -> GetProfileEntryOutputTypeDef:
        """
        Retrieves a profile entry by its profile identifier and entry identifier.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudextensions/client/get_profile_entry.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudextensions/client/#get_profile_entry)
        """

    def list_extension_versions(
        self, **kwargs: Unpack[ListExtensionVersionsInputTypeDef]
    ) -> ListExtensionVersionsOutputTypeDef:
        """
        Lists the released versions of an extension, newest first, optionally filtered
        by a version selector.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudextensions/client/list_extension_versions.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudextensions/client/#list_extension_versions)
        """

    def list_extensions(
        self, **kwargs: Unpack[ListExtensionsInputTypeDef]
    ) -> ListExtensionsOutputTypeDef:
        """
        Lists released extensions.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudextensions/client/list_extensions.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudextensions/client/#list_extensions)
        """

    def list_profile_entries(
        self, **kwargs: Unpack[ListProfileEntriesInputTypeDef]
    ) -> ListProfileEntriesOutputTypeDef:
        """
        Lists profile entries for a given profile.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudextensions/client/list_profile_entries.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudextensions/client/#list_profile_entries)
        """

    def list_profiles(
        self, **kwargs: Unpack[ListProfilesInputTypeDef]
    ) -> ListProfilesOutputTypeDef:
        """
        Lists profiles in the account, optionally filtered by name.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudextensions/client/list_profiles.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudextensions/client/#list_profiles)
        """

    def list_tags_for_resource(
        self, **kwargs: Unpack[ListTagsForResourceInputTypeDef]
    ) -> ListTagsForResourceOutputTypeDef:
        """
        Lists the tags on a profile or profile entry.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudextensions/client/list_tags_for_resource.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudextensions/client/#list_tags_for_resource)
        """

    def tag_resource(self, **kwargs: Unpack[TagResourceInputTypeDef]) -> dict[str, Any]:
        """
        Adds tags to a profile or profile entry.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudextensions/client/tag_resource.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudextensions/client/#tag_resource)
        """

    def untag_resource(self, **kwargs: Unpack[UntagResourceInputTypeDef]) -> dict[str, Any]:
        """
        Removes tags from a profile or profile entry.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudextensions/client/untag_resource.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudextensions/client/#untag_resource)
        """

    def update_profile(
        self, **kwargs: Unpack[UpdateProfileInputTypeDef]
    ) -> UpdateProfileOutputTypeDef:
        """
        Updates a profile's mutable properties.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudextensions/client/update_profile.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudextensions/client/#update_profile)
        """

    def update_profile_entry(
        self, **kwargs: Unpack[UpdateProfileEntryInputTypeDef]
    ) -> UpdateProfileEntryOutputTypeDef:
        """
        Updates a profile entry's configuration.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudextensions/client/update_profile_entry.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudextensions/client/#update_profile_entry)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_extension_versions"]
    ) -> ListExtensionVersionsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudextensions/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudextensions/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_extensions"]
    ) -> ListExtensionsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudextensions/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudextensions/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_profile_entries"]
    ) -> ListProfileEntriesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudextensions/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudextensions/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_profiles"]
    ) -> ListProfilesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudextensions/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudextensions/client/#get_paginator)
        """
