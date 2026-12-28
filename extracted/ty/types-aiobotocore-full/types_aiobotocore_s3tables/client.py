"""
Type annotations for s3tables service Client.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_s3tables/client/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session
    from types_aiobotocore_s3tables.client import S3TablesClient

    session = get_session()
    async with session.create_client("s3tables") as client:
        client: S3TablesClient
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
    ListNamespacesPaginator,
    ListStorageLensConfigurationsPaginator,
    ListTableBucketsPaginator,
    ListTableMigrationsPaginator,
    ListTablesPaginator,
)
from .type_defs import (
    CompleteTableMigrationRequestTypeDef,
    CreateNamespaceRequestTypeDef,
    CreateNamespaceResponseTypeDef,
    CreateTableBucketRequestTypeDef,
    CreateTableBucketResponseTypeDef,
    CreateTableRequestTypeDef,
    CreateTableResponseTypeDef,
    DeleteNamespaceRequestTypeDef,
    DeleteStorageLensConfigurationRequestTypeDef,
    DeleteTableBucketEncryptionRequestTypeDef,
    DeleteTableBucketMetricsConfigurationRequestTypeDef,
    DeleteTableBucketPolicyRequestTypeDef,
    DeleteTableBucketReplicationRequestTypeDef,
    DeleteTableBucketRequestTypeDef,
    DeleteTablePolicyRequestTypeDef,
    DeleteTableReplicationRequestTypeDef,
    DeleteTableRequestTypeDef,
    DisassociateTableReplicationRequestTypeDef,
    EmptyResponseMetadataTypeDef,
    GetChannelRequestTypeDef,
    GetChannelResponseTypeDef,
    GetNamespaceRequestTypeDef,
    GetNamespaceResponseTypeDef,
    GetStorageLensConfigurationRequestTypeDef,
    GetStorageLensConfigurationResponseTypeDef,
    GetTableBucketEncryptionRequestTypeDef,
    GetTableBucketEncryptionResponseTypeDef,
    GetTableBucketLoggingRequestTypeDef,
    GetTableBucketLoggingResponseTypeDef,
    GetTableBucketMaintenanceConfigurationRequestTypeDef,
    GetTableBucketMaintenanceConfigurationResponseTypeDef,
    GetTableBucketMetricsConfigurationRequestTypeDef,
    GetTableBucketMetricsConfigurationResponseTypeDef,
    GetTableBucketPolicyRequestTypeDef,
    GetTableBucketPolicyResponseTypeDef,
    GetTableBucketReplicationRequestTypeDef,
    GetTableBucketReplicationResponseTypeDef,
    GetTableBucketRequestTypeDef,
    GetTableBucketResponseTypeDef,
    GetTableBucketStorageClassRequestTypeDef,
    GetTableBucketStorageClassResponseTypeDef,
    GetTableEncryptionRequestTypeDef,
    GetTableEncryptionResponseTypeDef,
    GetTableMaintenanceConfigurationRequestTypeDef,
    GetTableMaintenanceConfigurationResponseTypeDef,
    GetTableMaintenanceJobStatusRequestTypeDef,
    GetTableMaintenanceJobStatusResponseTypeDef,
    GetTableMetadataLocationRequestTypeDef,
    GetTableMetadataLocationResponseTypeDef,
    GetTableMigrationRequestTypeDef,
    GetTableMigrationResponseTypeDef,
    GetTablePolicyRequestTypeDef,
    GetTablePolicyResponseTypeDef,
    GetTableRecordExpirationConfigurationRequestTypeDef,
    GetTableRecordExpirationConfigurationResponseTypeDef,
    GetTableRecordExpirationJobStatusRequestTypeDef,
    GetTableRecordExpirationJobStatusResponseTypeDef,
    GetTableReplicationRequestTypeDef,
    GetTableReplicationResponseTypeDef,
    GetTableReplicationStatusRequestTypeDef,
    GetTableReplicationStatusResponseTypeDef,
    GetTableRequestTypeDef,
    GetTableResponseTypeDef,
    GetTableStorageClassRequestTypeDef,
    GetTableStorageClassResponseTypeDef,
    ListNamespacesRequestTypeDef,
    ListNamespacesResponseTypeDef,
    ListStorageLensConfigurationsRequestTypeDef,
    ListStorageLensConfigurationsResponseTypeDef,
    ListTableBucketsRequestTypeDef,
    ListTableBucketsResponseTypeDef,
    ListTableMigrationsRequestTypeDef,
    ListTableMigrationsResponseTypeDef,
    ListTablesRequestTypeDef,
    ListTablesResponseTypeDef,
    ListTagsForResourceRequestTypeDef,
    ListTagsForResourceResponseTypeDef,
    PutRowsRequestTypeDef,
    PutRowsResponseTypeDef,
    PutStorageLensConfigurationRequestTypeDef,
    PutStorageLensConfigurationResponseTypeDef,
    PutTableBucketEncryptionRequestTypeDef,
    PutTableBucketLoggingRequestTypeDef,
    PutTableBucketMaintenanceConfigurationRequestTypeDef,
    PutTableBucketMetricsConfigurationRequestTypeDef,
    PutTableBucketPolicyRequestTypeDef,
    PutTableBucketReplicationRequestTypeDef,
    PutTableBucketReplicationResponseTypeDef,
    PutTableBucketStorageClassRequestTypeDef,
    PutTableMaintenanceConfigurationRequestTypeDef,
    PutTablePolicyRequestTypeDef,
    PutTableRecordExpirationConfigurationRequestTypeDef,
    PutTableReplicationRequestTypeDef,
    PutTableReplicationResponseTypeDef,
    RenameTableRequestTypeDef,
    StartTableMigrationRequestTypeDef,
    StartTableMigrationResponseTypeDef,
    SyncTableMigrationRequestTypeDef,
    SyncTableMigrationResponseTypeDef,
    TagResourceRequestTypeDef,
    UntagResourceRequestTypeDef,
    UpdateTableMetadataLocationRequestTypeDef,
    UpdateTableMetadataLocationResponseTypeDef,
    UpdateTableMigrationRequestTypeDef,
    UpdateTableMigrationResponseTypeDef,
)

if sys.version_info >= (3, 12):
    from typing import Literal, Self, Unpack
else:
    from typing_extensions import Literal, Self, Unpack


__all__ = ("S3TablesClient",)


class Exceptions(BaseClientExceptions):
    AccessDeniedException: type[BotocoreClientError]
    BadRequestException: type[BotocoreClientError]
    ClientError: type[BotocoreClientError]
    ConflictException: type[BotocoreClientError]
    ForbiddenException: type[BotocoreClientError]
    InternalServerErrorException: type[BotocoreClientError]
    MethodNotAllowedException: type[BotocoreClientError]
    NotFoundException: type[BotocoreClientError]
    ServiceUnavailableException: type[BotocoreClientError]
    TooManyRequestsException: type[BotocoreClientError]


class S3TablesClient(AioBaseClient):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3tables.html#S3Tables.Client)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_s3tables/client/)
    """

    meta: ClientMeta

    @property
    def exceptions(self) -> Exceptions:
        """
        S3TablesClient exceptions.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3tables.html#S3Tables.Client)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_s3tables/client/#exceptions)
        """

    def can_paginate(self, operation_name: str) -> bool:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3tables/client/can_paginate.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_s3tables/client/#can_paginate)
        """

    async def generate_presigned_url(
        self,
        ClientMethod: str,
        Params: Mapping[str, Any] = ...,
        ExpiresIn: int = 3600,
        HttpMethod: str = ...,
    ) -> str:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3tables/client/generate_presigned_url.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_s3tables/client/#generate_presigned_url)
        """

    async def complete_table_migration(
        self, **kwargs: Unpack[CompleteTableMigrationRequestTypeDef]
    ) -> EmptyResponseMetadataTypeDef:
        """
        Completes the migration of a table.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3tables/client/complete_table_migration.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_s3tables/client/#complete_table_migration)
        """

    async def create_namespace(
        self, **kwargs: Unpack[CreateNamespaceRequestTypeDef]
    ) -> CreateNamespaceResponseTypeDef:
        """
        Creates a namespace.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3tables/client/create_namespace.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_s3tables/client/#create_namespace)
        """

    async def create_table(
        self, **kwargs: Unpack[CreateTableRequestTypeDef]
    ) -> CreateTableResponseTypeDef:
        """
        Creates a new table associated with the given namespace in a table bucket.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3tables/client/create_table.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_s3tables/client/#create_table)
        """

    async def create_table_bucket(
        self, **kwargs: Unpack[CreateTableBucketRequestTypeDef]
    ) -> CreateTableBucketResponseTypeDef:
        """
        Creates a table bucket.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3tables/client/create_table_bucket.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_s3tables/client/#create_table_bucket)
        """

    async def delete_namespace(
        self, **kwargs: Unpack[DeleteNamespaceRequestTypeDef]
    ) -> EmptyResponseMetadataTypeDef:
        """
        Deletes a namespace.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3tables/client/delete_namespace.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_s3tables/client/#delete_namespace)
        """

    async def delete_storage_lens_configuration(
        self, **kwargs: Unpack[DeleteStorageLensConfigurationRequestTypeDef]
    ) -> EmptyResponseMetadataTypeDef:
        """
        Deletes an Amazon S3 Storage Lens for Tables configuration.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3tables/client/delete_storage_lens_configuration.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_s3tables/client/#delete_storage_lens_configuration)
        """

    async def delete_table(
        self, **kwargs: Unpack[DeleteTableRequestTypeDef]
    ) -> EmptyResponseMetadataTypeDef:
        """
        Deletes a table.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3tables/client/delete_table.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_s3tables/client/#delete_table)
        """

    async def delete_table_bucket(
        self, **kwargs: Unpack[DeleteTableBucketRequestTypeDef]
    ) -> EmptyResponseMetadataTypeDef:
        """
        Deletes a table bucket.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3tables/client/delete_table_bucket.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_s3tables/client/#delete_table_bucket)
        """

    async def delete_table_bucket_encryption(
        self, **kwargs: Unpack[DeleteTableBucketEncryptionRequestTypeDef]
    ) -> EmptyResponseMetadataTypeDef:
        """
        Deletes the encryption configuration for a table bucket.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3tables/client/delete_table_bucket_encryption.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_s3tables/client/#delete_table_bucket_encryption)
        """

    async def delete_table_bucket_metrics_configuration(
        self, **kwargs: Unpack[DeleteTableBucketMetricsConfigurationRequestTypeDef]
    ) -> EmptyResponseMetadataTypeDef:
        """
        Deletes the metrics configuration for a table bucket.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3tables/client/delete_table_bucket_metrics_configuration.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_s3tables/client/#delete_table_bucket_metrics_configuration)
        """

    async def delete_table_bucket_policy(
        self, **kwargs: Unpack[DeleteTableBucketPolicyRequestTypeDef]
    ) -> EmptyResponseMetadataTypeDef:
        """
        Deletes a table bucket policy.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3tables/client/delete_table_bucket_policy.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_s3tables/client/#delete_table_bucket_policy)
        """

    async def delete_table_bucket_replication(
        self, **kwargs: Unpack[DeleteTableBucketReplicationRequestTypeDef]
    ) -> EmptyResponseMetadataTypeDef:
        """
        Deletes the replication configuration for a table bucket.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3tables/client/delete_table_bucket_replication.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_s3tables/client/#delete_table_bucket_replication)
        """

    async def delete_table_policy(
        self, **kwargs: Unpack[DeleteTablePolicyRequestTypeDef]
    ) -> EmptyResponseMetadataTypeDef:
        """
        Deletes a table policy.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3tables/client/delete_table_policy.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_s3tables/client/#delete_table_policy)
        """

    async def delete_table_replication(
        self, **kwargs: Unpack[DeleteTableReplicationRequestTypeDef]
    ) -> EmptyResponseMetadataTypeDef:
        """
        Deletes the replication configuration for a specific table.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3tables/client/delete_table_replication.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_s3tables/client/#delete_table_replication)
        """

    async def disassociate_table_replication(
        self, **kwargs: Unpack[DisassociateTableReplicationRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Disassociates a replica table from replication, making it a standalone writable
        table.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3tables/client/disassociate_table_replication.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_s3tables/client/#disassociate_table_replication)
        """

    async def get_channel(
        self, **kwargs: Unpack[GetChannelRequestTypeDef]
    ) -> GetChannelResponseTypeDef:
        """
        Gets the current state of a table's channel in Amazon S3 Tables.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3tables/client/get_channel.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_s3tables/client/#get_channel)
        """

    async def get_namespace(
        self, **kwargs: Unpack[GetNamespaceRequestTypeDef]
    ) -> GetNamespaceResponseTypeDef:
        """
        Gets details about a namespace.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3tables/client/get_namespace.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_s3tables/client/#get_namespace)
        """

    async def get_storage_lens_configuration(
        self, **kwargs: Unpack[GetStorageLensConfigurationRequestTypeDef]
    ) -> GetStorageLensConfigurationResponseTypeDef:
        """
        Gets an Amazon S3 Storage Lens for Tables configuration.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3tables/client/get_storage_lens_configuration.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_s3tables/client/#get_storage_lens_configuration)
        """

    async def get_table(self, **kwargs: Unpack[GetTableRequestTypeDef]) -> GetTableResponseTypeDef:
        """
        Gets details about a table.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3tables/client/get_table.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_s3tables/client/#get_table)
        """

    async def get_table_bucket(
        self, **kwargs: Unpack[GetTableBucketRequestTypeDef]
    ) -> GetTableBucketResponseTypeDef:
        """
        Gets details on a table bucket.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3tables/client/get_table_bucket.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_s3tables/client/#get_table_bucket)
        """

    async def get_table_bucket_encryption(
        self, **kwargs: Unpack[GetTableBucketEncryptionRequestTypeDef]
    ) -> GetTableBucketEncryptionResponseTypeDef:
        """
        Gets the encryption configuration for a table bucket.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3tables/client/get_table_bucket_encryption.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_s3tables/client/#get_table_bucket_encryption)
        """

    async def get_table_bucket_logging(
        self, **kwargs: Unpack[GetTableBucketLoggingRequestTypeDef]
    ) -> GetTableBucketLoggingResponseTypeDef:
        """
        Gets the server access logging configuration for a table bucket.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3tables/client/get_table_bucket_logging.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_s3tables/client/#get_table_bucket_logging)
        """

    async def get_table_bucket_maintenance_configuration(
        self, **kwargs: Unpack[GetTableBucketMaintenanceConfigurationRequestTypeDef]
    ) -> GetTableBucketMaintenanceConfigurationResponseTypeDef:
        """
        Gets details about a maintenance configuration for a given table bucket.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3tables/client/get_table_bucket_maintenance_configuration.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_s3tables/client/#get_table_bucket_maintenance_configuration)
        """

    async def get_table_bucket_metrics_configuration(
        self, **kwargs: Unpack[GetTableBucketMetricsConfigurationRequestTypeDef]
    ) -> GetTableBucketMetricsConfigurationResponseTypeDef:
        """
        Gets the metrics configuration for a table bucket.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3tables/client/get_table_bucket_metrics_configuration.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_s3tables/client/#get_table_bucket_metrics_configuration)
        """

    async def get_table_bucket_policy(
        self, **kwargs: Unpack[GetTableBucketPolicyRequestTypeDef]
    ) -> GetTableBucketPolicyResponseTypeDef:
        """
        Gets details about a table bucket policy.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3tables/client/get_table_bucket_policy.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_s3tables/client/#get_table_bucket_policy)
        """

    async def get_table_bucket_replication(
        self, **kwargs: Unpack[GetTableBucketReplicationRequestTypeDef]
    ) -> GetTableBucketReplicationResponseTypeDef:
        """
        Retrieves the replication configuration for a table bucket.This operation
        returns the IAM role, <code>versionToken</code>, and replication rules that
        define how tables in this bucket are replicated to other buckets.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3tables/client/get_table_bucket_replication.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_s3tables/client/#get_table_bucket_replication)
        """

    async def get_table_bucket_storage_class(
        self, **kwargs: Unpack[GetTableBucketStorageClassRequestTypeDef]
    ) -> GetTableBucketStorageClassResponseTypeDef:
        """
        Retrieves the storage class configuration for a specific table.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3tables/client/get_table_bucket_storage_class.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_s3tables/client/#get_table_bucket_storage_class)
        """

    async def get_table_encryption(
        self, **kwargs: Unpack[GetTableEncryptionRequestTypeDef]
    ) -> GetTableEncryptionResponseTypeDef:
        """
        Gets the encryption configuration for a table.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3tables/client/get_table_encryption.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_s3tables/client/#get_table_encryption)
        """

    async def get_table_maintenance_configuration(
        self, **kwargs: Unpack[GetTableMaintenanceConfigurationRequestTypeDef]
    ) -> GetTableMaintenanceConfigurationResponseTypeDef:
        """
        Gets details about the maintenance configuration of a table.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3tables/client/get_table_maintenance_configuration.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_s3tables/client/#get_table_maintenance_configuration)
        """

    async def get_table_maintenance_job_status(
        self, **kwargs: Unpack[GetTableMaintenanceJobStatusRequestTypeDef]
    ) -> GetTableMaintenanceJobStatusResponseTypeDef:
        """
        Gets the status of a maintenance job for a table.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3tables/client/get_table_maintenance_job_status.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_s3tables/client/#get_table_maintenance_job_status)
        """

    async def get_table_metadata_location(
        self, **kwargs: Unpack[GetTableMetadataLocationRequestTypeDef]
    ) -> GetTableMetadataLocationResponseTypeDef:
        """
        Gets the location of the table metadata.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3tables/client/get_table_metadata_location.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_s3tables/client/#get_table_metadata_location)
        """

    async def get_table_migration(
        self, **kwargs: Unpack[GetTableMigrationRequestTypeDef]
    ) -> GetTableMigrationResponseTypeDef:
        """
        Gets the details of a migration, including its state, the reason it failed, its
        statistics and the location of its reports.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3tables/client/get_table_migration.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_s3tables/client/#get_table_migration)
        """

    async def get_table_policy(
        self, **kwargs: Unpack[GetTablePolicyRequestTypeDef]
    ) -> GetTablePolicyResponseTypeDef:
        """
        Gets details about a table policy.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3tables/client/get_table_policy.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_s3tables/client/#get_table_policy)
        """

    async def get_table_record_expiration_configuration(
        self, **kwargs: Unpack[GetTableRecordExpirationConfigurationRequestTypeDef]
    ) -> GetTableRecordExpirationConfigurationResponseTypeDef:
        """
        Retrieves the expiration configuration settings for records in a table, and the
        status of the configuration.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3tables/client/get_table_record_expiration_configuration.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_s3tables/client/#get_table_record_expiration_configuration)
        """

    async def get_table_record_expiration_job_status(
        self, **kwargs: Unpack[GetTableRecordExpirationJobStatusRequestTypeDef]
    ) -> GetTableRecordExpirationJobStatusResponseTypeDef:
        """
        Retrieves the status, metrics, and details of the latest record expiration job
        for a table.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3tables/client/get_table_record_expiration_job_status.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_s3tables/client/#get_table_record_expiration_job_status)
        """

    async def get_table_replication(
        self, **kwargs: Unpack[GetTableReplicationRequestTypeDef]
    ) -> GetTableReplicationResponseTypeDef:
        """
        Retrieves the replication configuration for a specific table.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3tables/client/get_table_replication.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_s3tables/client/#get_table_replication)
        """

    async def get_table_replication_status(
        self, **kwargs: Unpack[GetTableReplicationStatusRequestTypeDef]
    ) -> GetTableReplicationStatusResponseTypeDef:
        """
        Retrieves the replication status for a table, including the status of
        replication to each destination.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3tables/client/get_table_replication_status.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_s3tables/client/#get_table_replication_status)
        """

    async def get_table_storage_class(
        self, **kwargs: Unpack[GetTableStorageClassRequestTypeDef]
    ) -> GetTableStorageClassResponseTypeDef:
        """
        Retrieves the storage class configuration for a specific table.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3tables/client/get_table_storage_class.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_s3tables/client/#get_table_storage_class)
        """

    async def list_namespaces(
        self, **kwargs: Unpack[ListNamespacesRequestTypeDef]
    ) -> ListNamespacesResponseTypeDef:
        """
        Lists the namespaces within a table bucket.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3tables/client/list_namespaces.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_s3tables/client/#list_namespaces)
        """

    async def list_storage_lens_configurations(
        self, **kwargs: Unpack[ListStorageLensConfigurationsRequestTypeDef]
    ) -> ListStorageLensConfigurationsResponseTypeDef:
        """
        Lists the Amazon S3 Storage Lens for Tables configurations in your account
        whose home Region is the Region that you send the request to.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3tables/client/list_storage_lens_configurations.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_s3tables/client/#list_storage_lens_configurations)
        """

    async def list_table_buckets(
        self, **kwargs: Unpack[ListTableBucketsRequestTypeDef]
    ) -> ListTableBucketsResponseTypeDef:
        """
        Lists table buckets for your account.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3tables/client/list_table_buckets.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_s3tables/client/#list_table_buckets)
        """

    async def list_table_migrations(
        self, **kwargs: Unpack[ListTableMigrationsRequestTypeDef]
    ) -> ListTableMigrationsResponseTypeDef:
        """
        Lists the migrations whose destination is in a table bucket, a namespace or a
        table.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3tables/client/list_table_migrations.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_s3tables/client/#list_table_migrations)
        """

    async def list_tables(
        self, **kwargs: Unpack[ListTablesRequestTypeDef]
    ) -> ListTablesResponseTypeDef:
        """
        List tables in the given table bucket.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3tables/client/list_tables.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_s3tables/client/#list_tables)
        """

    async def list_tags_for_resource(
        self, **kwargs: Unpack[ListTagsForResourceRequestTypeDef]
    ) -> ListTagsForResourceResponseTypeDef:
        """
        Lists all of the tags applied to a specified Amazon S3 Tables resource.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3tables/client/list_tags_for_resource.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_s3tables/client/#list_tags_for_resource)
        """

    async def put_rows(self, **kwargs: Unpack[PutRowsRequestTypeDef]) -> PutRowsResponseTypeDef:
        """
        The <code>PutRows</code> operation writes rows to a channel of a table in
        Amazon S3 Tables, so that you can stream data into the table.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3tables/client/put_rows.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_s3tables/client/#put_rows)
        """

    async def put_storage_lens_configuration(
        self, **kwargs: Unpack[PutStorageLensConfigurationRequestTypeDef]
    ) -> PutStorageLensConfigurationResponseTypeDef:
        """
        Creates a new Amazon S3 Storage Lens for Tables configuration, or replaces an
        existing configuration that has the same ID.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3tables/client/put_storage_lens_configuration.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_s3tables/client/#put_storage_lens_configuration)
        """

    async def put_table_bucket_encryption(
        self, **kwargs: Unpack[PutTableBucketEncryptionRequestTypeDef]
    ) -> EmptyResponseMetadataTypeDef:
        """
        Sets the encryption configuration for a table bucket.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3tables/client/put_table_bucket_encryption.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_s3tables/client/#put_table_bucket_encryption)
        """

    async def put_table_bucket_logging(
        self, **kwargs: Unpack[PutTableBucketLoggingRequestTypeDef]
    ) -> EmptyResponseMetadataTypeDef:
        """
        Sets, updates, or removes the server access logging configuration for a table
        bucket.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3tables/client/put_table_bucket_logging.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_s3tables/client/#put_table_bucket_logging)
        """

    async def put_table_bucket_maintenance_configuration(
        self, **kwargs: Unpack[PutTableBucketMaintenanceConfigurationRequestTypeDef]
    ) -> EmptyResponseMetadataTypeDef:
        """
        Creates a new maintenance configuration or replaces an existing maintenance
        configuration for a table bucket.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3tables/client/put_table_bucket_maintenance_configuration.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_s3tables/client/#put_table_bucket_maintenance_configuration)
        """

    async def put_table_bucket_metrics_configuration(
        self, **kwargs: Unpack[PutTableBucketMetricsConfigurationRequestTypeDef]
    ) -> EmptyResponseMetadataTypeDef:
        """
        Sets the metrics configuration for a table bucket.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3tables/client/put_table_bucket_metrics_configuration.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_s3tables/client/#put_table_bucket_metrics_configuration)
        """

    async def put_table_bucket_policy(
        self, **kwargs: Unpack[PutTableBucketPolicyRequestTypeDef]
    ) -> EmptyResponseMetadataTypeDef:
        """
        Creates a new table bucket policy or replaces an existing table bucket policy
        for a table bucket.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3tables/client/put_table_bucket_policy.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_s3tables/client/#put_table_bucket_policy)
        """

    async def put_table_bucket_replication(
        self, **kwargs: Unpack[PutTableBucketReplicationRequestTypeDef]
    ) -> PutTableBucketReplicationResponseTypeDef:
        """
        Creates or updates the replication configuration for a table bucket.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3tables/client/put_table_bucket_replication.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_s3tables/client/#put_table_bucket_replication)
        """

    async def put_table_bucket_storage_class(
        self, **kwargs: Unpack[PutTableBucketStorageClassRequestTypeDef]
    ) -> EmptyResponseMetadataTypeDef:
        """
        Sets or updates the storage class configuration for a table bucket.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3tables/client/put_table_bucket_storage_class.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_s3tables/client/#put_table_bucket_storage_class)
        """

    async def put_table_maintenance_configuration(
        self, **kwargs: Unpack[PutTableMaintenanceConfigurationRequestTypeDef]
    ) -> EmptyResponseMetadataTypeDef:
        """
        Creates a new maintenance configuration or replaces an existing maintenance
        configuration for a table.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3tables/client/put_table_maintenance_configuration.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_s3tables/client/#put_table_maintenance_configuration)
        """

    async def put_table_policy(
        self, **kwargs: Unpack[PutTablePolicyRequestTypeDef]
    ) -> EmptyResponseMetadataTypeDef:
        """
        Creates a new table policy or replaces an existing table policy for a table.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3tables/client/put_table_policy.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_s3tables/client/#put_table_policy)
        """

    async def put_table_record_expiration_configuration(
        self, **kwargs: Unpack[PutTableRecordExpirationConfigurationRequestTypeDef]
    ) -> EmptyResponseMetadataTypeDef:
        """
        Creates or updates the expiration configuration settings for records in a
        table, including the status of the configuration.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3tables/client/put_table_record_expiration_configuration.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_s3tables/client/#put_table_record_expiration_configuration)
        """

    async def put_table_replication(
        self, **kwargs: Unpack[PutTableReplicationRequestTypeDef]
    ) -> PutTableReplicationResponseTypeDef:
        """
        Creates or updates the replication configuration for a specific table.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3tables/client/put_table_replication.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_s3tables/client/#put_table_replication)
        """

    async def rename_table(
        self, **kwargs: Unpack[RenameTableRequestTypeDef]
    ) -> EmptyResponseMetadataTypeDef:
        """
        Renames a table or a namespace.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3tables/client/rename_table.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_s3tables/client/#rename_table)
        """

    async def start_table_migration(
        self, **kwargs: Unpack[StartTableMigrationRequestTypeDef]
    ) -> StartTableMigrationResponseTypeDef:
        """
        Starts migrating an Amazon Web Services Glue Data Catalog table into a new
        table in a table bucket.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3tables/client/start_table_migration.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_s3tables/client/#start_table_migration)
        """

    async def sync_table_migration(
        self, **kwargs: Unpack[SyncTableMigrationRequestTypeDef]
    ) -> SyncTableMigrationResponseTypeDef:
        """
        Migrates the changes in the source table since the previous start or sync, such
        as added and deleted source objects, into the destination table.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3tables/client/sync_table_migration.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_s3tables/client/#sync_table_migration)
        """

    async def tag_resource(self, **kwargs: Unpack[TagResourceRequestTypeDef]) -> dict[str, Any]:
        """
        Applies one or more user-defined tags to an Amazon S3 Tables resource or
        updates existing tags.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3tables/client/tag_resource.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_s3tables/client/#tag_resource)
        """

    async def untag_resource(self, **kwargs: Unpack[UntagResourceRequestTypeDef]) -> dict[str, Any]:
        """
        Removes the specified user-defined tags from an Amazon S3 Tables resource.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3tables/client/untag_resource.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_s3tables/client/#untag_resource)
        """

    async def update_table_metadata_location(
        self, **kwargs: Unpack[UpdateTableMetadataLocationRequestTypeDef]
    ) -> UpdateTableMetadataLocationResponseTypeDef:
        """
        Updates the metadata location for a table.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3tables/client/update_table_metadata_location.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_s3tables/client/#update_table_metadata_location)
        """

    async def update_table_migration(
        self, **kwargs: Unpack[UpdateTableMigrationRequestTypeDef]
    ) -> UpdateTableMigrationResponseTypeDef:
        """
        Requests a state change for a migration.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3tables/client/update_table_migration.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_s3tables/client/#update_table_migration)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_namespaces"]
    ) -> ListNamespacesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3tables/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_s3tables/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_storage_lens_configurations"]
    ) -> ListStorageLensConfigurationsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3tables/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_s3tables/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_table_buckets"]
    ) -> ListTableBucketsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3tables/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_s3tables/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_table_migrations"]
    ) -> ListTableMigrationsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3tables/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_s3tables/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_tables"]
    ) -> ListTablesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3tables/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_s3tables/client/#get_paginator)
        """

    async def __aenter__(self) -> Self:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3tables.html#S3Tables.Client)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_s3tables/client/)
        """

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3tables.html#S3Tables.Client)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_s3tables/client/)
        """
