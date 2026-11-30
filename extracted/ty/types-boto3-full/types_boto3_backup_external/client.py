"""
Type annotations for backup-external service Client.

[Documentation](https://youtype.github.io/types_boto3_docs/types_boto3_backup_external/client/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from boto3.session import Session
    from types_boto3_backup_external.client import BackupExternalClient

    session = Session()
    client: BackupExternalClient = session.client("backup-external")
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
    from typing import Literal, Unpack
else:
    from typing_extensions import Literal, Unpack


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


class BackupExternalClient(BaseClient):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external.html#BackupExternal.Client)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_backup_external/client/)
    """

    meta: ClientMeta

    @property
    def exceptions(self) -> Exceptions:
        """
        BackupExternalClient exceptions.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external.html#BackupExternal.Client)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_backup_external/client/#exceptions)
        """

    def can_paginate(self, operation_name: str) -> bool:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/client/can_paginate.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_backup_external/client/#can_paginate)
        """

    def generate_presigned_url(
        self,
        ClientMethod: str,
        Params: Mapping[str, Any] = ...,
        ExpiresIn: int = 3600,
        HttpMethod: str = ...,
    ) -> str:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/client/generate_presigned_url.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_backup_external/client/#generate_presigned_url)
        """

    def associate_disk(self, **kwargs: Unpack[AssociateDiskInputTypeDef]) -> dict[str, Any]:
        """
        Associates a disk with the specified appliance node for data or metadata
        storage.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/client/associate_disk.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_backup_external/client/#associate_disk)
        """

    def create_appliance(
        self, **kwargs: Unpack[CreateApplianceInputTypeDef]
    ) -> CreateApplianceOutputTypeDef:
        """
        Creates an appliance with the specified network configuration and returns its
        activation information.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/client/create_appliance.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_backup_external/client/#create_appliance)
        """

    def create_resource_provider(
        self, **kwargs: Unpack[CreateResourceProviderInputTypeDef]
    ) -> CreateResourceProviderOutputTypeDef:
        """
        Creates a resource provider on the specified appliance with configuration for
        the provider and its resource targets.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/client/create_resource_provider.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_backup_external/client/#create_resource_provider)
        """

    def delete_appliance(
        self, **kwargs: Unpack[DeleteApplianceInputTypeDef]
    ) -> DeleteApplianceOutputTypeDef:
        """
        Deletes the specified appliance.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/client/delete_appliance.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_backup_external/client/#delete_appliance)
        """

    def delete_node(self, **kwargs: Unpack[DeleteNodeInputTypeDef]) -> DeleteNodeOutputTypeDef:
        """
        Deletes the specified node from an appliance.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/client/delete_node.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_backup_external/client/#delete_node)
        """

    def delete_resource_provider(
        self, **kwargs: Unpack[DeleteResourceProviderInputTypeDef]
    ) -> dict[str, Any]:
        """
        Deletes the specified resource provider.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/client/delete_resource_provider.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_backup_external/client/#delete_resource_provider)
        """

    def delete_resource_target(
        self, **kwargs: Unpack[DeleteResourceTargetInputTypeDef]
    ) -> dict[str, Any]:
        """
        Deletes the specified resource target.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/client/delete_resource_target.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_backup_external/client/#delete_resource_target)
        """

    def get_activation_credentials(
        self, **kwargs: Unpack[GetActivationCredentialsInputTypeDef]
    ) -> GetActivationCredentialsOutputTypeDef:
        """
        Returns activation credentials and image information for the specified
        appliance.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/client/get_activation_credentials.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_backup_external/client/#get_activation_credentials)
        """

    def get_agent_download(
        self, **kwargs: Unpack[GetAgentDownloadInputTypeDef]
    ) -> GetAgentDownloadOutputTypeDef:
        """
        Returns the agent installer download URL and version for the specified
        appliance and platform.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/client/get_agent_download.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_backup_external/client/#get_agent_download)
        """

    def get_agent_upgrade_settings(
        self, **kwargs: Unpack[GetAgentUpgradeSettingsInputTypeDef]
    ) -> GetAgentUpgradeSettingsOutputTypeDef:
        """
        Retrieves the current auto-upgrade settings for an appliance.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/client/get_agent_upgrade_settings.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_backup_external/client/#get_agent_upgrade_settings)
        """

    def get_appliance(
        self, **kwargs: Unpack[GetApplianceInputTypeDef]
    ) -> GetApplianceOutputTypeDef:
        """
        Returns the configuration and status of the specified appliance.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/client/get_appliance.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_backup_external/client/#get_appliance)
        """

    def get_appliance_sizing_recommendation(
        self, **kwargs: Unpack[GetApplianceSizingRecommendationInputTypeDef]
    ) -> GetApplianceSizingRecommendationOutputTypeDef:
        """
        Returns appliance sizing recommendations for the specified workloads and
        projection period.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/client/get_appliance_sizing_recommendation.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_backup_external/client/#get_appliance_sizing_recommendation)
        """

    def get_node(self, **kwargs: Unpack[GetNodeInputTypeDef]) -> GetNodeOutputTypeDef:
        """
        Returns information about the specified appliance node.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/client/get_node.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_backup_external/client/#get_node)
        """

    def get_resource_provider(
        self, **kwargs: Unpack[GetResourceProviderInputTypeDef]
    ) -> GetResourceProviderOutputTypeDef:
        """
        Returns configuration, metadata, and status information for the specified
        resource provider.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/client/get_resource_provider.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_backup_external/client/#get_resource_provider)
        """

    def get_resource_target(
        self, **kwargs: Unpack[GetResourceTargetInputTypeDef]
    ) -> GetResourceTargetOutputTypeDef:
        """
        Returns configuration, metadata, and status information for the specified
        resource target.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/client/get_resource_target.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_backup_external/client/#get_resource_target)
        """

    def list_appliances(
        self, **kwargs: Unpack[ListAppliancesInputTypeDef]
    ) -> ListAppliancesOutputTypeDef:
        """
        Returns a list of appliances.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/client/list_appliances.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_backup_external/client/#list_appliances)
        """

    def list_disks(self, **kwargs: Unpack[ListDisksInputTypeDef]) -> ListDisksOutputTypeDef:
        """
        Returns a list of disks attached to the specified appliance node.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/client/list_disks.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_backup_external/client/#list_disks)
        """

    def list_nodes(self, **kwargs: Unpack[ListNodesInputTypeDef]) -> ListNodesOutputTypeDef:
        """
        Returns a list of nodes belonging to the specified appliance.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/client/list_nodes.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_backup_external/client/#list_nodes)
        """

    def list_resource_providers(
        self, **kwargs: Unpack[ListResourceProvidersInputTypeDef]
    ) -> ListResourceProvidersOutputTypeDef:
        """
        Returns a list of resource providers, optionally filtered by appliance or
        provider type.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/client/list_resource_providers.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_backup_external/client/#list_resource_providers)
        """

    def list_resource_targets(
        self, **kwargs: Unpack[ListResourceTargetsInputTypeDef]
    ) -> ListResourceTargetsOutputTypeDef:
        """
        Returns a list of resource targets, optionally filtered by resource provider or
        target type.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/client/list_resource_targets.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_backup_external/client/#list_resource_targets)
        """

    def list_tags(self, **kwargs: Unpack[ListTagsInputTypeDef]) -> ListTagsOutputTypeDef:
        """
        Returns the tags associated with the specified resource.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/client/list_tags.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_backup_external/client/#list_tags)
        """

    def put_agent_upgrade_settings(
        self, **kwargs: Unpack[PutAgentUpgradeSettingsInputTypeDef]
    ) -> dict[str, Any]:
        """
        Configures per-appliance daily auto-upgrade settings.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/client/put_agent_upgrade_settings.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_backup_external/client/#put_agent_upgrade_settings)
        """

    def start_resource_provider_agent_upgrade(
        self, **kwargs: Unpack[StartResourceProviderAgentUpgradeInputTypeDef]
    ) -> StartResourceProviderAgentUpgradeOutputTypeDef:
        """
        Starts an agent upgrade for the specified resource provider.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/client/start_resource_provider_agent_upgrade.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_backup_external/client/#start_resource_provider_agent_upgrade)
        """

    def start_resource_provider_migration(
        self, **kwargs: Unpack[StartResourceProviderMigrationInputTypeDef]
    ) -> StartResourceProviderMigrationOutputTypeDef:
        """
        Starts migration of the specified resource provider to another appliance.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/client/start_resource_provider_migration.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_backup_external/client/#start_resource_provider_migration)
        """

    def start_resource_provider_sync(
        self, **kwargs: Unpack[StartResourceProviderSyncInputTypeDef]
    ) -> StartResourceProviderSyncOutputTypeDef:
        """
        Starts synchronization of the resource targets for the specified resource
        provider.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/client/start_resource_provider_sync.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_backup_external/client/#start_resource_provider_sync)
        """

    def tag_resource(self, **kwargs: Unpack[TagResourceInputTypeDef]) -> dict[str, Any]:
        """
        Adds or updates tags on the specified resource.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/client/tag_resource.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_backup_external/client/#tag_resource)
        """

    def untag_resource(self, **kwargs: Unpack[UntagResourceInputTypeDef]) -> dict[str, Any]:
        """
        Removes the specified tags from a resource.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/client/untag_resource.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_backup_external/client/#untag_resource)
        """

    def update_appliance(
        self, **kwargs: Unpack[UpdateApplianceInputTypeDef]
    ) -> UpdateApplianceOutputTypeDef:
        """
        Updates the name, configuration, or operation mode of the specified appliance.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/client/update_appliance.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_backup_external/client/#update_appliance)
        """

    def update_resource_provider(
        self, **kwargs: Unpack[UpdateResourceProviderInputTypeDef]
    ) -> dict[str, Any]:
        """
        Updates the configuration of the specified resource provider.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/client/update_resource_provider.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_backup_external/client/#update_resource_provider)
        """

    def update_resource_target(
        self, **kwargs: Unpack[UpdateResourceTargetInputTypeDef]
    ) -> dict[str, Any]:
        """
        Updates the name or backup configuration of the specified resource target.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/client/update_resource_target.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_backup_external/client/#update_resource_target)
        """

    def verify_nodes(self, **kwargs: Unpack[VerifyNodesInputTypeDef]) -> VerifyNodesOutputTypeDef:
        """
        Verifies the specified nodes, which must have a status of
        <code>PENDING_VERIFICATION</code>, so that they can be added to the appliance.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/client/verify_nodes.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_backup_external/client/#verify_nodes)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_appliances"]
    ) -> ListAppliancesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_backup_external/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_disks"]
    ) -> ListDisksPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_backup_external/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_nodes"]
    ) -> ListNodesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_backup_external/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_resource_providers"]
    ) -> ListResourceProvidersPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_backup_external/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_resource_targets"]
    ) -> ListResourceTargetsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_backup_external/client/#get_paginator)
        """
