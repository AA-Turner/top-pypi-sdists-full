"""
Type annotations for backup-external service Client.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_backup_external/client/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session
    from types_aiobotocore_backup_external.client import BackupExternalClient

    session = get_session()
    async with session.create_client("backup-external") as client:
        client: BackupExternalClient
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
    ListAppliancesPaginator,
    ListDisksPaginator,
    ListNodesPaginator,
    ListResourceProvidersPaginator,
    ListResourceTargetsPaginator,
)
from .type_defs import (
    AssociateDiskInputTypeDef,
    CreateApplianceInputTypeDef,
    CreateApplianceOutputTypeDef,
    CreateResourceProviderInputTypeDef,
    CreateResourceProviderOutputTypeDef,
    DeleteApplianceInputTypeDef,
    DeleteApplianceOutputTypeDef,
    DeleteNodeInputTypeDef,
    DeleteNodeOutputTypeDef,
    DeleteResourceProviderInputTypeDef,
    DeleteResourceTargetInputTypeDef,
    GetActivationCredentialsInputTypeDef,
    GetActivationCredentialsOutputTypeDef,
    GetAgentDownloadInputTypeDef,
    GetAgentDownloadOutputTypeDef,
    GetAgentUpgradeSettingsInputTypeDef,
    GetAgentUpgradeSettingsOutputTypeDef,
    GetApplianceInputTypeDef,
    GetApplianceOutputTypeDef,
    GetApplianceSizingRecommendationInputTypeDef,
    GetApplianceSizingRecommendationOutputTypeDef,
    GetNodeInputTypeDef,
    GetNodeOutputTypeDef,
    GetResourceProviderInputTypeDef,
    GetResourceProviderOutputTypeDef,
    GetResourceTargetInputTypeDef,
    GetResourceTargetOutputTypeDef,
    ListAppliancesInputTypeDef,
    ListAppliancesOutputTypeDef,
    ListDisksInputTypeDef,
    ListDisksOutputTypeDef,
    ListNodesInputTypeDef,
    ListNodesOutputTypeDef,
    ListResourceProvidersInputTypeDef,
    ListResourceProvidersOutputTypeDef,
    ListResourceTargetsInputTypeDef,
    ListResourceTargetsOutputTypeDef,
    ListTagsInputTypeDef,
    ListTagsOutputTypeDef,
    PutAgentUpgradeSettingsInputTypeDef,
    StartResourceProviderAgentUpgradeInputTypeDef,
    StartResourceProviderAgentUpgradeOutputTypeDef,
    StartResourceProviderMigrationInputTypeDef,
    StartResourceProviderMigrationOutputTypeDef,
    StartResourceProviderSyncInputTypeDef,
    StartResourceProviderSyncOutputTypeDef,
    TagResourceInputTypeDef,
    UntagResourceInputTypeDef,
    UpdateApplianceInputTypeDef,
    UpdateApplianceOutputTypeDef,
    UpdateResourceProviderInputTypeDef,
    UpdateResourceTargetInputTypeDef,
    VerifyNodesInputTypeDef,
    VerifyNodesOutputTypeDef,
)

if sys.version_info >= (3, 12):
    from typing import Literal, Self, Unpack
else:
    from typing_extensions import Literal, Self, Unpack


__all__ = ("BackupExternalClient",)


class Exceptions(BaseClientExceptions):
    AccessDeniedException: type[BotocoreClientError]
    ClientError: type[BotocoreClientError]
    ConflictException: type[BotocoreClientError]
    InternalServerException: type[BotocoreClientError]
    ResourceNotFoundException: type[BotocoreClientError]
    ServiceQuotaExceededException: type[BotocoreClientError]
    ThrottlingException: type[BotocoreClientError]
    ValidationException: type[BotocoreClientError]


class BackupExternalClient(AioBaseClient):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external.html#BackupExternal.Client)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_backup_external/client/)
    """

    meta: ClientMeta

    @property
    def exceptions(self) -> Exceptions:
        """
        BackupExternalClient exceptions.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external.html#BackupExternal.Client)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_backup_external/client/#exceptions)
        """

    def can_paginate(self, operation_name: str) -> bool:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/client/can_paginate.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_backup_external/client/#can_paginate)
        """

    async def generate_presigned_url(
        self,
        ClientMethod: str,
        Params: Mapping[str, Any] = ...,
        ExpiresIn: int = 3600,
        HttpMethod: str = ...,
    ) -> str:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/client/generate_presigned_url.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_backup_external/client/#generate_presigned_url)
        """

    async def associate_disk(self, **kwargs: Unpack[AssociateDiskInputTypeDef]) -> dict[str, Any]:
        """
        Associates a disk with the specified appliance node for data or metadata
        storage.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/client/associate_disk.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_backup_external/client/#associate_disk)
        """

    async def create_appliance(
        self, **kwargs: Unpack[CreateApplianceInputTypeDef]
    ) -> CreateApplianceOutputTypeDef:
        """
        Creates an appliance with the specified network configuration and returns its
        activation information.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/client/create_appliance.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_backup_external/client/#create_appliance)
        """

    async def create_resource_provider(
        self, **kwargs: Unpack[CreateResourceProviderInputTypeDef]
    ) -> CreateResourceProviderOutputTypeDef:
        """
        Creates a resource provider on the specified appliance with configuration for
        the provider and its resource targets.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/client/create_resource_provider.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_backup_external/client/#create_resource_provider)
        """

    async def delete_appliance(
        self, **kwargs: Unpack[DeleteApplianceInputTypeDef]
    ) -> DeleteApplianceOutputTypeDef:
        """
        Deletes the specified appliance.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/client/delete_appliance.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_backup_external/client/#delete_appliance)
        """

    async def delete_node(
        self, **kwargs: Unpack[DeleteNodeInputTypeDef]
    ) -> DeleteNodeOutputTypeDef:
        """
        Deletes the specified node from an appliance.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/client/delete_node.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_backup_external/client/#delete_node)
        """

    async def delete_resource_provider(
        self, **kwargs: Unpack[DeleteResourceProviderInputTypeDef]
    ) -> dict[str, Any]:
        """
        Deletes the specified resource provider.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/client/delete_resource_provider.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_backup_external/client/#delete_resource_provider)
        """

    async def delete_resource_target(
        self, **kwargs: Unpack[DeleteResourceTargetInputTypeDef]
    ) -> dict[str, Any]:
        """
        Deletes the specified resource target.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/client/delete_resource_target.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_backup_external/client/#delete_resource_target)
        """

    async def get_activation_credentials(
        self, **kwargs: Unpack[GetActivationCredentialsInputTypeDef]
    ) -> GetActivationCredentialsOutputTypeDef:
        """
        Returns activation credentials and image information for the specified
        appliance.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/client/get_activation_credentials.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_backup_external/client/#get_activation_credentials)
        """

    async def get_agent_download(
        self, **kwargs: Unpack[GetAgentDownloadInputTypeDef]
    ) -> GetAgentDownloadOutputTypeDef:
        """
        Returns the agent installer download URL and version for the specified
        appliance and platform.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/client/get_agent_download.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_backup_external/client/#get_agent_download)
        """

    async def get_agent_upgrade_settings(
        self, **kwargs: Unpack[GetAgentUpgradeSettingsInputTypeDef]
    ) -> GetAgentUpgradeSettingsOutputTypeDef:
        """
        Retrieves the current auto-upgrade settings for an appliance.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/client/get_agent_upgrade_settings.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_backup_external/client/#get_agent_upgrade_settings)
        """

    async def get_appliance(
        self, **kwargs: Unpack[GetApplianceInputTypeDef]
    ) -> GetApplianceOutputTypeDef:
        """
        Returns the configuration and status of the specified appliance.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/client/get_appliance.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_backup_external/client/#get_appliance)
        """

    async def get_appliance_sizing_recommendation(
        self, **kwargs: Unpack[GetApplianceSizingRecommendationInputTypeDef]
    ) -> GetApplianceSizingRecommendationOutputTypeDef:
        """
        Returns appliance sizing recommendations for the specified workloads and
        projection period.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/client/get_appliance_sizing_recommendation.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_backup_external/client/#get_appliance_sizing_recommendation)
        """

    async def get_node(self, **kwargs: Unpack[GetNodeInputTypeDef]) -> GetNodeOutputTypeDef:
        """
        Returns information about the specified appliance node.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/client/get_node.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_backup_external/client/#get_node)
        """

    async def get_resource_provider(
        self, **kwargs: Unpack[GetResourceProviderInputTypeDef]
    ) -> GetResourceProviderOutputTypeDef:
        """
        Returns configuration, metadata, and status information for the specified
        resource provider.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/client/get_resource_provider.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_backup_external/client/#get_resource_provider)
        """

    async def get_resource_target(
        self, **kwargs: Unpack[GetResourceTargetInputTypeDef]
    ) -> GetResourceTargetOutputTypeDef:
        """
        Returns configuration, metadata, and status information for the specified
        resource target.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/client/get_resource_target.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_backup_external/client/#get_resource_target)
        """

    async def list_appliances(
        self, **kwargs: Unpack[ListAppliancesInputTypeDef]
    ) -> ListAppliancesOutputTypeDef:
        """
        Returns a list of appliances.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/client/list_appliances.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_backup_external/client/#list_appliances)
        """

    async def list_disks(self, **kwargs: Unpack[ListDisksInputTypeDef]) -> ListDisksOutputTypeDef:
        """
        Returns a list of disks attached to the specified appliance node.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/client/list_disks.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_backup_external/client/#list_disks)
        """

    async def list_nodes(self, **kwargs: Unpack[ListNodesInputTypeDef]) -> ListNodesOutputTypeDef:
        """
        Returns a list of nodes belonging to the specified appliance.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/client/list_nodes.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_backup_external/client/#list_nodes)
        """

    async def list_resource_providers(
        self, **kwargs: Unpack[ListResourceProvidersInputTypeDef]
    ) -> ListResourceProvidersOutputTypeDef:
        """
        Returns a list of resource providers, optionally filtered by appliance or
        provider type.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/client/list_resource_providers.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_backup_external/client/#list_resource_providers)
        """

    async def list_resource_targets(
        self, **kwargs: Unpack[ListResourceTargetsInputTypeDef]
    ) -> ListResourceTargetsOutputTypeDef:
        """
        Returns a list of resource targets, optionally filtered by resource provider or
        target type.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/client/list_resource_targets.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_backup_external/client/#list_resource_targets)
        """

    async def list_tags(self, **kwargs: Unpack[ListTagsInputTypeDef]) -> ListTagsOutputTypeDef:
        """
        Returns the tags associated with the specified resource.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/client/list_tags.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_backup_external/client/#list_tags)
        """

    async def put_agent_upgrade_settings(
        self, **kwargs: Unpack[PutAgentUpgradeSettingsInputTypeDef]
    ) -> dict[str, Any]:
        """
        Configures per-appliance daily auto-upgrade settings.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/client/put_agent_upgrade_settings.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_backup_external/client/#put_agent_upgrade_settings)
        """

    async def start_resource_provider_agent_upgrade(
        self, **kwargs: Unpack[StartResourceProviderAgentUpgradeInputTypeDef]
    ) -> StartResourceProviderAgentUpgradeOutputTypeDef:
        """
        Starts an agent upgrade for the specified resource provider.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/client/start_resource_provider_agent_upgrade.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_backup_external/client/#start_resource_provider_agent_upgrade)
        """

    async def start_resource_provider_migration(
        self, **kwargs: Unpack[StartResourceProviderMigrationInputTypeDef]
    ) -> StartResourceProviderMigrationOutputTypeDef:
        """
        Starts migration of the specified resource provider to another appliance.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/client/start_resource_provider_migration.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_backup_external/client/#start_resource_provider_migration)
        """

    async def start_resource_provider_sync(
        self, **kwargs: Unpack[StartResourceProviderSyncInputTypeDef]
    ) -> StartResourceProviderSyncOutputTypeDef:
        """
        Starts synchronization of the resource targets for the specified resource
        provider.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/client/start_resource_provider_sync.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_backup_external/client/#start_resource_provider_sync)
        """

    async def tag_resource(self, **kwargs: Unpack[TagResourceInputTypeDef]) -> dict[str, Any]:
        """
        Adds or updates tags on the specified resource.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/client/tag_resource.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_backup_external/client/#tag_resource)
        """

    async def untag_resource(self, **kwargs: Unpack[UntagResourceInputTypeDef]) -> dict[str, Any]:
        """
        Removes the specified tags from a resource.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/client/untag_resource.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_backup_external/client/#untag_resource)
        """

    async def update_appliance(
        self, **kwargs: Unpack[UpdateApplianceInputTypeDef]
    ) -> UpdateApplianceOutputTypeDef:
        """
        Updates the name, configuration, or operation mode of the specified appliance.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/client/update_appliance.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_backup_external/client/#update_appliance)
        """

    async def update_resource_provider(
        self, **kwargs: Unpack[UpdateResourceProviderInputTypeDef]
    ) -> dict[str, Any]:
        """
        Updates the configuration of the specified resource provider.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/client/update_resource_provider.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_backup_external/client/#update_resource_provider)
        """

    async def update_resource_target(
        self, **kwargs: Unpack[UpdateResourceTargetInputTypeDef]
    ) -> dict[str, Any]:
        """
        Updates the name or backup configuration of the specified resource target.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/client/update_resource_target.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_backup_external/client/#update_resource_target)
        """

    async def verify_nodes(
        self, **kwargs: Unpack[VerifyNodesInputTypeDef]
    ) -> VerifyNodesOutputTypeDef:
        """
        Verifies the specified nodes, which must have a status of
        <code>PENDING_VERIFICATION</code>, so that they can be added to the appliance.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/client/verify_nodes.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_backup_external/client/#verify_nodes)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_appliances"]
    ) -> ListAppliancesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_backup_external/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_disks"]
    ) -> ListDisksPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_backup_external/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_nodes"]
    ) -> ListNodesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_backup_external/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_resource_providers"]
    ) -> ListResourceProvidersPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_backup_external/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_resource_targets"]
    ) -> ListResourceTargetsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_backup_external/client/#get_paginator)
        """

    async def __aenter__(self) -> Self:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external.html#BackupExternal.Client)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_backup_external/client/)
        """

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external.html#BackupExternal.Client)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_backup_external/client/)
        """
