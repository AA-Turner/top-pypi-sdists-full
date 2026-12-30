"""
Type annotations for mgn service type definitions.

[Documentation](https://youtype.github.io/types_boto3_docs/types_boto3_mgn/type_defs/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from types_boto3_mgn.type_defs import ApplicationAggregatedStatusTypeDef

    data: ApplicationAggregatedStatusTypeDef = ...
    ```
"""

from __future__ import annotations

import sys
from collections.abc import Mapping, Sequence
from datetime import datetime
from typing import Any, Union

from .literals import (
    ActionCategoryType,
    ApplicationHealthStatusType,
    ApplicationProgressStatusType,
    BootModeType,
    ChangeServerLifeCycleStateSourceServerLifecycleStateType,
    CodeGenerationOutputFormatStatusType,
    CodeGenerationOutputFormatTypeType,
    DataReplicationErrorStringType,
    DataReplicationInitiationStepNameType,
    DataReplicationInitiationStepStatusType,
    DataReplicationStateType,
    DefinitionTypeType,
    DeleteOnTerminationType,
    ExecutionStageActivityType,
    ExecutionStageType,
    ExecutionStatusType,
    ExportStatusType,
    FirstBootType,
    ImportErrorTypeType,
    ImportFileEnrichmentStatusType,
    ImportStatusType,
    InitiatedByType,
    InsightLevelType,
    InsightProducerNameType,
    InsightProducerTypeType,
    InsightTypeType,
    InternetProtocolType,
    IpAssignmentStrategyType,
    JobLogEventType,
    JobStatusType,
    JobTypeType,
    LastKnownCheckStatusType,
    LastKnownCheckTypeType,
    LaunchDispositionType,
    LaunchStatusType,
    LifeCycleStateType,
    NetworkMigrationAnalysisResultStatusType,
    NetworkMigrationCodeGenerationArtifactSubTypeType,
    NetworkMigrationCodeGenerationArtifactTypeType,
    NetworkMigrationCodeGenerationSegmentTypeType,
    NetworkMigrationDeployedStackStatusType,
    NetworkMigrationFailedResourceStatusType,
    NetworkMigrationJobStatusType,
    NetworkMigrationMapperSegmentTypeType,
    OutpostSnapshotLocationType,
    PostLaunchActionExecutionStatusType,
    PostLaunchActionsDeploymentTypeType,
    RemoteSourceActionInvocationStatusType,
    RemoteSourceActionJobStatusType,
    ReplicationConfigurationDataPlaneRoutingType,
    ReplicationConfigurationDefaultLargeStagingDiskTypeType,
    ReplicationConfigurationEbsEncryptionType,
    ReplicationConfigurationReplicatedDiskStagingDiskTypeType,
    ReplicationTypeType,
    SecurityGroupMappingStrategyType,
    SourceEnvironmentType,
    SsmDocumentTypeType,
    SsmParameterStoreParameterTypeType,
    StorageTypeType,
    TargetDeploymentType,
    TargetInstanceTypeRightSizingMethodType,
    TargetNetworkTopologyType,
    VolumeTypeType,
    VpcProvisioningStrategyType,
    WaveHealthStatusType,
    WaveProgressStatusType,
)

if sys.version_info >= (3, 12):
    from typing import Literal, NotRequired, TypedDict
else:
    from typing_extensions import Literal, NotRequired, TypedDict


__all__ = (
    "ApplicationAggregatedStatusTypeDef",
    "ApplicationResponseTypeDef",
    "ApplicationTypeDef",
    "ArchiveApplicationRequestTypeDef",
    "ArchiveWaveRequestTypeDef",
    "AssociateApplicationsRequestTypeDef",
    "AssociateSourceServersRequestTypeDef",
    "CPUTypeDef",
    "ChangeServerLifeCycleStateRequestTypeDef",
    "ChangeServerLifeCycleStateSourceServerLifecycleTypeDef",
    "ChecksumTypeDef",
    "CidrMappingTypeDef",
    "CodeGenerationOutputFormatStatusDetailsTypeDef",
    "ConnectorResponseTypeDef",
    "ConnectorSsmCommandConfigTypeDef",
    "ConnectorTypeDef",
    "CreateApplicationRequestTypeDef",
    "CreateConnectorRequestTypeDef",
    "CreateLaunchConfigurationTemplateRequestTypeDef",
    "CreateNetworkMigrationDefinitionRequestTypeDef",
    "CreateOperationTypeDef",
    "CreateRemoteSourceActionRequestTypeDef",
    "CreateRemoteSourceActionResponseTypeDef",
    "CreateReplicationConfigurationTemplateRequestTypeDef",
    "CreateWaveRequestTypeDef",
    "DataReplicationErrorTypeDef",
    "DataReplicationInfoReplicatedDiskTypeDef",
    "DataReplicationInfoTypeDef",
    "DataReplicationInitiationStepTypeDef",
    "DataReplicationInitiationTypeDef",
    "DeleteApplicationRequestTypeDef",
    "DeleteConnectorRequestTypeDef",
    "DeleteJobRequestTypeDef",
    "DeleteLaunchConfigurationTemplateRequestTypeDef",
    "DeleteNetworkMigrationDefinitionRequestTypeDef",
    "DeleteRemoteSourceActionRequestTypeDef",
    "DeleteReplicationConfigurationTemplateRequestTypeDef",
    "DeleteSourceServerRequestTypeDef",
    "DeleteVcenterClientRequestTypeDef",
    "DeleteWaveRequestTypeDef",
    "DescribeJobLogItemsRequestPaginateTypeDef",
    "DescribeJobLogItemsRequestTypeDef",
    "DescribeJobLogItemsResponseTypeDef",
    "DescribeJobsRequestFiltersTypeDef",
    "DescribeJobsRequestPaginateTypeDef",
    "DescribeJobsRequestTypeDef",
    "DescribeJobsResponseTypeDef",
    "DescribeLaunchConfigurationTemplatesRequestPaginateTypeDef",
    "DescribeLaunchConfigurationTemplatesRequestTypeDef",
    "DescribeLaunchConfigurationTemplatesResponseTypeDef",
    "DescribeReplicationConfigurationTemplatesRequestPaginateTypeDef",
    "DescribeReplicationConfigurationTemplatesRequestTypeDef",
    "DescribeReplicationConfigurationTemplatesResponseTypeDef",
    "DescribeSourceServersRequestFiltersTypeDef",
    "DescribeSourceServersRequestPaginateTypeDef",
    "DescribeSourceServersRequestTypeDef",
    "DescribeSourceServersResponseTypeDef",
    "DescribeVcenterClientsRequestPaginateTypeDef",
    "DescribeVcenterClientsRequestTypeDef",
    "DescribeVcenterClientsResponseTypeDef",
    "DisassociateApplicationsRequestTypeDef",
    "DisassociateSourceServersRequestTypeDef",
    "DisconnectFromServiceRequestTypeDef",
    "DiskTypeDef",
    "EmptyResponseMetadataTypeDef",
    "EnrichmentSourceS3ConfigurationTypeDef",
    "EnrichmentTargetS3ConfigurationTypeDef",
    "ExportErrorDataTypeDef",
    "ExportTaskErrorTypeDef",
    "ExportTaskSummaryTypeDef",
    "ExportTaskTypeDef",
    "FinalizeCutoverRequestTypeDef",
    "FsxOntapConfigurationTypeDef",
    "GetLaunchConfigurationDefaultsRequestTypeDef",
    "GetLaunchConfigurationDefaultsResponseTypeDef",
    "GetLaunchConfigurationRequestTypeDef",
    "GetNetworkMigrationDefinitionRequestTypeDef",
    "GetNetworkMigrationMapperSegmentConstructRequestTypeDef",
    "GetNetworkMigrationMapperSegmentConstructResponseTypeDef",
    "GetReplicationConfigurationRequestTypeDef",
    "IdentificationHintsTypeDef",
    "ImportErrorDataTypeDef",
    "ImportFileEnrichmentTypeDef",
    "ImportTaskErrorTypeDef",
    "ImportTaskSummaryApplicationsTypeDef",
    "ImportTaskSummaryServersTypeDef",
    "ImportTaskSummaryTypeDef",
    "ImportTaskSummaryWavesTypeDef",
    "ImportTaskTypeDef",
    "InsightMessageTypeDef",
    "JobLogEventDataTypeDef",
    "JobLogTypeDef",
    "JobPostLaunchActionsLaunchStatusTypeDef",
    "JobTypeDef",
    "LastKnownCheckTypeDef",
    "LaunchConfigurationTemplateResponseTypeDef",
    "LaunchConfigurationTemplateTypeDef",
    "LaunchConfigurationTypeDef",
    "LaunchTemplateDiskConfTypeDef",
    "LaunchedInstanceTypeDef",
    "LicensingTypeDef",
    "LifeCycleLastCutoverFinalizedTypeDef",
    "LifeCycleLastCutoverInitiatedTypeDef",
    "LifeCycleLastCutoverRevertedTypeDef",
    "LifeCycleLastCutoverTypeDef",
    "LifeCycleLastTestFinalizedTypeDef",
    "LifeCycleLastTestInitiatedTypeDef",
    "LifeCycleLastTestRevertedTypeDef",
    "LifeCycleLastTestTypeDef",
    "LifeCycleTypeDef",
    "ListApplicationsRequestFiltersTypeDef",
    "ListApplicationsRequestPaginateTypeDef",
    "ListApplicationsRequestTypeDef",
    "ListApplicationsResponseTypeDef",
    "ListConnectorsRequestFiltersTypeDef",
    "ListConnectorsRequestPaginateTypeDef",
    "ListConnectorsRequestTypeDef",
    "ListConnectorsResponseTypeDef",
    "ListExportErrorsRequestPaginateTypeDef",
    "ListExportErrorsRequestTypeDef",
    "ListExportErrorsResponseTypeDef",
    "ListExportsRequestFiltersTypeDef",
    "ListExportsRequestPaginateTypeDef",
    "ListExportsRequestTypeDef",
    "ListExportsResponseTypeDef",
    "ListImportErrorsRequestPaginateTypeDef",
    "ListImportErrorsRequestTypeDef",
    "ListImportErrorsResponseTypeDef",
    "ListImportFileEnrichmentsFiltersTypeDef",
    "ListImportFileEnrichmentsRequestPaginateTypeDef",
    "ListImportFileEnrichmentsRequestTypeDef",
    "ListImportFileEnrichmentsResponseTypeDef",
    "ListImportsRequestFiltersTypeDef",
    "ListImportsRequestPaginateTypeDef",
    "ListImportsRequestTypeDef",
    "ListImportsResponseTypeDef",
    "ListManagedAccountsRequestPaginateTypeDef",
    "ListManagedAccountsRequestTypeDef",
    "ListManagedAccountsResponseTypeDef",
    "ListNetworkMigrationAnalysesFiltersTypeDef",
    "ListNetworkMigrationAnalysesRequestPaginateTypeDef",
    "ListNetworkMigrationAnalysesRequestTypeDef",
    "ListNetworkMigrationAnalysesResponseTypeDef",
    "ListNetworkMigrationAnalysisResultsFiltersTypeDef",
    "ListNetworkMigrationAnalysisResultsRequestPaginateTypeDef",
    "ListNetworkMigrationAnalysisResultsRequestTypeDef",
    "ListNetworkMigrationAnalysisResultsResponseTypeDef",
    "ListNetworkMigrationCodeGenerationSegmentsFiltersTypeDef",
    "ListNetworkMigrationCodeGenerationSegmentsRequestPaginateTypeDef",
    "ListNetworkMigrationCodeGenerationSegmentsRequestTypeDef",
    "ListNetworkMigrationCodeGenerationSegmentsResponseTypeDef",
    "ListNetworkMigrationCodeGenerationsFiltersTypeDef",
    "ListNetworkMigrationCodeGenerationsRequestPaginateTypeDef",
    "ListNetworkMigrationCodeGenerationsRequestTypeDef",
    "ListNetworkMigrationCodeGenerationsResponseTypeDef",
    "ListNetworkMigrationDefinitionsRequestFiltersTypeDef",
    "ListNetworkMigrationDefinitionsRequestPaginateTypeDef",
    "ListNetworkMigrationDefinitionsRequestTypeDef",
    "ListNetworkMigrationDefinitionsResponseTypeDef",
    "ListNetworkMigrationDeployedStacksRequestPaginateTypeDef",
    "ListNetworkMigrationDeployedStacksRequestTypeDef",
    "ListNetworkMigrationDeployedStacksResponseTypeDef",
    "ListNetworkMigrationDeployerJobFiltersTypeDef",
    "ListNetworkMigrationDeployerJobResponseTypeDef",
    "ListNetworkMigrationDeploymentsRequestPaginateTypeDef",
    "ListNetworkMigrationDeploymentsRequestTypeDef",
    "ListNetworkMigrationExecutionRequestFiltersTypeDef",
    "ListNetworkMigrationExecutionsRequestPaginateTypeDef",
    "ListNetworkMigrationExecutionsRequestTypeDef",
    "ListNetworkMigrationExecutionsResponseTypeDef",
    "ListNetworkMigrationInsightsFiltersTypeDef",
    "ListNetworkMigrationInsightsRequestPaginateTypeDef",
    "ListNetworkMigrationInsightsRequestTypeDef",
    "ListNetworkMigrationInsightsResponseTypeDef",
    "ListNetworkMigrationMapperSegmentConstructsFiltersTypeDef",
    "ListNetworkMigrationMapperSegmentConstructsRequestPaginateTypeDef",
    "ListNetworkMigrationMapperSegmentConstructsRequestTypeDef",
    "ListNetworkMigrationMapperSegmentConstructsResponseTypeDef",
    "ListNetworkMigrationMapperSegmentsFiltersTypeDef",
    "ListNetworkMigrationMapperSegmentsRequestPaginateTypeDef",
    "ListNetworkMigrationMapperSegmentsRequestTypeDef",
    "ListNetworkMigrationMapperSegmentsResponseTypeDef",
    "ListNetworkMigrationMappingUpdatesFiltersTypeDef",
    "ListNetworkMigrationMappingUpdatesRequestPaginateTypeDef",
    "ListNetworkMigrationMappingUpdatesRequestTypeDef",
    "ListNetworkMigrationMappingUpdatesResponseTypeDef",
    "ListNetworkMigrationMappingsFiltersTypeDef",
    "ListNetworkMigrationMappingsRequestPaginateTypeDef",
    "ListNetworkMigrationMappingsRequestTypeDef",
    "ListNetworkMigrationMappingsResponseTypeDef",
    "ListRemoteSourceActionInvocationResultsRequestPaginateTypeDef",
    "ListRemoteSourceActionInvocationResultsRequestTypeDef",
    "ListRemoteSourceActionInvocationResultsResponseTypeDef",
    "ListRemoteSourceActionInvocationsRequestFiltersTypeDef",
    "ListRemoteSourceActionInvocationsRequestPaginateTypeDef",
    "ListRemoteSourceActionInvocationsRequestTypeDef",
    "ListRemoteSourceActionInvocationsResponseTypeDef",
    "ListRemoteSourceActionJobsRequestFiltersTypeDef",
    "ListRemoteSourceActionJobsRequestPaginateTypeDef",
    "ListRemoteSourceActionJobsRequestTypeDef",
    "ListRemoteSourceActionJobsResponseTypeDef",
    "ListRemoteSourceActionsRequestFiltersTypeDef",
    "ListRemoteSourceActionsRequestPaginateTypeDef",
    "ListRemoteSourceActionsRequestTypeDef",
    "ListRemoteSourceActionsResponseTypeDef",
    "ListSourceServerActionsRequestPaginateTypeDef",
    "ListSourceServerActionsRequestTypeDef",
    "ListSourceServerActionsResponseTypeDef",
    "ListTagsForResourceRequestTypeDef",
    "ListTagsForResourceResponseTypeDef",
    "ListTemplateActionsRequestPaginateTypeDef",
    "ListTemplateActionsRequestTypeDef",
    "ListTemplateActionsResponseTypeDef",
    "ListWavesRequestFiltersTypeDef",
    "ListWavesRequestPaginateTypeDef",
    "ListWavesRequestTypeDef",
    "ListWavesResponseTypeDef",
    "ManagedAccountTypeDef",
    "MarkAsArchivedRequestTypeDef",
    "MergeConstructTypeDef",
    "MergeOperationTypeDef",
    "NetworkInterfaceTypeDef",
    "NetworkMigrationAnalysisJobDetailsTypeDef",
    "NetworkMigrationAnalysisResultSourceTypeDef",
    "NetworkMigrationAnalysisResultTargetTypeDef",
    "NetworkMigrationAnalysisResultTypeDef",
    "NetworkMigrationCodeGenerationArtifactTypeDef",
    "NetworkMigrationCodeGenerationJobDetailsTypeDef",
    "NetworkMigrationCodeGenerationSegmentTypeDef",
    "NetworkMigrationDefinitionSummaryTypeDef",
    "NetworkMigrationDefinitionTypeDef",
    "NetworkMigrationDeployedStackDetailsTypeDef",
    "NetworkMigrationDeployerJobDetailsTypeDef",
    "NetworkMigrationExecutionTypeDef",
    "NetworkMigrationFailedResourceDetailsTypeDef",
    "NetworkMigrationInsightTypeDef",
    "NetworkMigrationMapperSegmentConstructTypeDef",
    "NetworkMigrationMapperSegmentResponseTypeDef",
    "NetworkMigrationMapperSegmentTypeDef",
    "NetworkMigrationMappingJobDetailsTypeDef",
    "NetworkMigrationMappingUpdateJobDetailsTypeDef",
    "OSTypeDef",
    "OperationConfigurationUnionOutputTypeDef",
    "OperationConfigurationUnionTypeDef",
    "OperationConfigurationUnionUnionTypeDef",
    "OperationUnionTypeDef",
    "PaginatorConfigTypeDef",
    "ParticipatingServerTypeDef",
    "PauseReplicationRequestTypeDef",
    "PostLaunchActionsOutputTypeDef",
    "PostLaunchActionsStatusTypeDef",
    "PostLaunchActionsTypeDef",
    "PostLaunchActionsUnionTypeDef",
    "PutSourceServerActionRequestTypeDef",
    "PutTemplateActionRequestTypeDef",
    "RemoteSourceActionInvocationResultTypeDef",
    "RemoteSourceActionInvocationTypeDef",
    "RemoteSourceActionJobTypeDef",
    "RemoteSourceActionTypeDef",
    "RemoveSourceServerActionRequestTypeDef",
    "RemoveTemplateActionRequestTypeDef",
    "ReplicationConfigurationReplicatedDiskTypeDef",
    "ReplicationConfigurationTemplateResponseTypeDef",
    "ReplicationConfigurationTemplateTypeDef",
    "ReplicationConfigurationTypeDef",
    "ResourceConfigurationTypeDef",
    "ResponseMetadataTypeDef",
    "ResumeReplicationRequestTypeDef",
    "RetryDataReplicationRequestTypeDef",
    "S3BucketSourceTypeDef",
    "S3ConfigurationTypeDef",
    "SecurityGroupAssociationsOutputTypeDef",
    "SecurityGroupAssociationsTypeDef",
    "SecurityGroupAssociationsUnionTypeDef",
    "SecurityGroupConfigurationOutputTypeDef",
    "SecurityGroupConfigurationTypeDef",
    "SecurityGroupConfigurationUnionTypeDef",
    "SecurityGroupRuleConfigurationTypeDef",
    "SegmentCreateOperationTypeDef",
    "SegmentOperationTypeDef",
    "SegmentUpdateOperationTypeDef",
    "SourceConfigurationTypeDef",
    "SourcePropertiesTypeDef",
    "SourceS3ConfigurationTypeDef",
    "SourceServerActionDocumentResponseTypeDef",
    "SourceServerActionDocumentTypeDef",
    "SourceServerActionsRequestFiltersTypeDef",
    "SourceServerConnectorActionTypeDef",
    "SourceServerResponseTypeDef",
    "SourceServerTypeDef",
    "SourceServerVolumeConfigurationTypeDef",
    "SplitConstructTypeDef",
    "SplitOperationTypeDef",
    "SsmDocumentOutputTypeDef",
    "SsmDocumentTypeDef",
    "SsmExternalParameterTypeDef",
    "SsmParameterStoreParameterTypeDef",
    "StartCutoverRequestTypeDef",
    "StartCutoverResponseTypeDef",
    "StartExportRequestTypeDef",
    "StartExportResponseTypeDef",
    "StartImportFileEnrichmentRequestTypeDef",
    "StartImportFileEnrichmentResponseTypeDef",
    "StartImportRequestTypeDef",
    "StartImportResponseTypeDef",
    "StartNetworkMigrationAnalysisRequestTypeDef",
    "StartNetworkMigrationAnalysisResponseTypeDef",
    "StartNetworkMigrationCodeGenerationRequestTypeDef",
    "StartNetworkMigrationCodeGenerationResponseTypeDef",
    "StartNetworkMigrationDeployerJobResponseTypeDef",
    "StartNetworkMigrationDeploymentRequestTypeDef",
    "StartNetworkMigrationMappingRequestTypeDef",
    "StartNetworkMigrationMappingResponseTypeDef",
    "StartNetworkMigrationMappingUpdateConstructTypeDef",
    "StartNetworkMigrationMappingUpdateRequestTypeDef",
    "StartNetworkMigrationMappingUpdateResponseTypeDef",
    "StartNetworkMigrationMappingUpdateSegmentTypeDef",
    "StartRemoteSourceActionJobRequestTypeDef",
    "StartRemoteSourceActionJobResponseTypeDef",
    "StartReplicationRequestTypeDef",
    "StartTestRequestTypeDef",
    "StartTestResponseTypeDef",
    "StopReplicationRequestTypeDef",
    "StorageConfigurationTypeDef",
    "SubnetConfigurationTypeDef",
    "TagResourceRequestTypeDef",
    "TargetNetworkTypeDef",
    "TargetNetworkUpdateTypeDef",
    "TargetS3ConfigurationTypeDef",
    "TargetS3ConfigurationUpdateTypeDef",
    "TemplateActionDocumentResponseTypeDef",
    "TemplateActionDocumentTypeDef",
    "TemplateActionsRequestFiltersTypeDef",
    "TerminateTargetInstancesRequestTypeDef",
    "TerminateTargetInstancesResponseTypeDef",
    "UnarchiveApplicationRequestTypeDef",
    "UnarchiveWaveRequestTypeDef",
    "UntagResourceRequestTypeDef",
    "UpdateApplicationRequestTypeDef",
    "UpdateConnectorRequestTypeDef",
    "UpdateLaunchConfigurationDefaultsRequestTypeDef",
    "UpdateLaunchConfigurationDefaultsResponseTypeDef",
    "UpdateLaunchConfigurationRequestTypeDef",
    "UpdateLaunchConfigurationTemplateRequestTypeDef",
    "UpdateNetworkMigrationDefinitionRequestTypeDef",
    "UpdateNetworkMigrationMapperSegmentRequestTypeDef",
    "UpdateOperationTypeDef",
    "UpdateOperationV2TypeDef",
    "UpdateRemoteSourceActionRequestTypeDef",
    "UpdateRemoteSourceActionResponseTypeDef",
    "UpdateReplicationConfigurationRequestTypeDef",
    "UpdateReplicationConfigurationTemplateRequestTypeDef",
    "UpdateSourceServerReplicationTypeRequestTypeDef",
    "UpdateSourceServerRequestTypeDef",
    "UpdateWaveRequestTypeDef",
    "VcenterClientTypeDef",
    "WaveAggregatedStatusTypeDef",
    "WaveResponseTypeDef",
    "WaveTypeDef",
)


class ApplicationAggregatedStatusTypeDef(TypedDict):
    lastUpdateDateTime: NotRequired[str]
    healthStatus: NotRequired[ApplicationHealthStatusType]
    progressStatus: NotRequired[ApplicationProgressStatusType]
    totalSourceServers: NotRequired[int]


class ResponseMetadataTypeDef(TypedDict):
    RequestId: str
    HTTPStatusCode: int
    HTTPHeaders: dict[str, str]
    RetryAttempts: int
    HostId: NotRequired[str]


class ArchiveApplicationRequestTypeDef(TypedDict):
    applicationID: str
    accountID: NotRequired[str]


class ArchiveWaveRequestTypeDef(TypedDict):
    waveID: str
    accountID: NotRequired[str]


class AssociateApplicationsRequestTypeDef(TypedDict):
    waveID: str
    applicationIDs: Sequence[str]
    accountID: NotRequired[str]


class AssociateSourceServersRequestTypeDef(TypedDict):
    applicationID: str
    sourceServerIDs: Sequence[str]
    accountID: NotRequired[str]


class CPUTypeDef(TypedDict):
    cores: NotRequired[int]
    modelName: NotRequired[str]


class ChangeServerLifeCycleStateSourceServerLifecycleTypeDef(TypedDict):
    state: ChangeServerLifeCycleStateSourceServerLifecycleStateType


ChecksumTypeDef = TypedDict(
    "ChecksumTypeDef",
    {
        "encryptionAlgorithm": NotRequired[Literal["SHA256"]],
        "hash": NotRequired[str],
    },
)


class CidrMappingTypeDef(TypedDict):
    originalCidr: str
    updatedCidr: str


class CodeGenerationOutputFormatStatusDetailsTypeDef(TypedDict):
    status: NotRequired[CodeGenerationOutputFormatStatusType]
    statusDetailList: NotRequired[str]


class ConnectorSsmCommandConfigTypeDef(TypedDict):
    s3OutputEnabled: bool
    cloudWatchOutputEnabled: bool
    outputS3BucketName: NotRequired[str]
    cloudWatchLogGroupName: NotRequired[str]


class CreateApplicationRequestTypeDef(TypedDict):
    name: str
    description: NotRequired[str]
    tags: NotRequired[Mapping[str, str]]
    accountID: NotRequired[str]


class LaunchTemplateDiskConfTypeDef(TypedDict):
    volumeType: NotRequired[VolumeTypeType]
    iops: NotRequired[int]
    throughput: NotRequired[int]
    volumeInitializationRate: NotRequired[int]
    deleteOnTermination: NotRequired[bool]


class LicensingTypeDef(TypedDict):
    osByol: NotRequired[bool]


class TargetNetworkTypeDef(TypedDict):
    topology: TargetNetworkTopologyType
    inboundCidr: NotRequired[str]
    outboundCidr: NotRequired[str]
    inspectionCidr: NotRequired[str]


class TargetS3ConfigurationTypeDef(TypedDict):
    s3Bucket: str
    s3BucketOwner: str


class CreateRemoteSourceActionRequestTypeDef(TypedDict):
    name: str
    ssmParameterName: str
    description: NotRequired[str]
    timeoutSeconds: NotRequired[int]
    operatingSystem: NotRequired[str]
    tags: NotRequired[Mapping[str, str]]
    accountID: NotRequired[str]


class CreateWaveRequestTypeDef(TypedDict):
    name: str
    description: NotRequired[str]
    tags: NotRequired[Mapping[str, str]]
    accountID: NotRequired[str]


class DataReplicationErrorTypeDef(TypedDict):
    error: NotRequired[DataReplicationErrorStringType]
    rawError: NotRequired[str]


class DataReplicationInfoReplicatedDiskTypeDef(TypedDict):
    deviceName: NotRequired[str]
    totalStorageBytes: NotRequired[int]
    replicatedStorageBytes: NotRequired[int]
    rescannedStorageBytes: NotRequired[int]
    backloggedStorageBytes: NotRequired[int]


class DataReplicationInitiationStepTypeDef(TypedDict):
    name: NotRequired[DataReplicationInitiationStepNameType]
    status: NotRequired[DataReplicationInitiationStepStatusType]


class DeleteApplicationRequestTypeDef(TypedDict):
    applicationID: str
    accountID: NotRequired[str]


class DeleteConnectorRequestTypeDef(TypedDict):
    connectorID: str


class DeleteJobRequestTypeDef(TypedDict):
    jobID: str
    accountID: NotRequired[str]


class DeleteLaunchConfigurationTemplateRequestTypeDef(TypedDict):
    launchConfigurationTemplateID: str


class DeleteNetworkMigrationDefinitionRequestTypeDef(TypedDict):
    networkMigrationDefinitionID: str


class DeleteRemoteSourceActionRequestTypeDef(TypedDict):
    remoteSourceActionID: str
    accountID: NotRequired[str]


class DeleteReplicationConfigurationTemplateRequestTypeDef(TypedDict):
    replicationConfigurationTemplateID: str


class DeleteSourceServerRequestTypeDef(TypedDict):
    sourceServerID: str
    accountID: NotRequired[str]


class DeleteVcenterClientRequestTypeDef(TypedDict):
    vcenterClientID: str


class DeleteWaveRequestTypeDef(TypedDict):
    waveID: str
    accountID: NotRequired[str]


class PaginatorConfigTypeDef(TypedDict):
    MaxItems: NotRequired[int]
    PageSize: NotRequired[int]
    StartingToken: NotRequired[str]


class DescribeJobLogItemsRequestTypeDef(TypedDict):
    jobID: str
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]
    accountID: NotRequired[str]


class DescribeJobsRequestFiltersTypeDef(TypedDict):
    jobIDs: NotRequired[Sequence[str]]
    fromDate: NotRequired[str]
    toDate: NotRequired[str]


class DescribeLaunchConfigurationTemplatesRequestTypeDef(TypedDict):
    launchConfigurationTemplateIDs: NotRequired[Sequence[str]]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class DescribeReplicationConfigurationTemplatesRequestTypeDef(TypedDict):
    replicationConfigurationTemplateIDs: NotRequired[Sequence[str]]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class DescribeSourceServersRequestFiltersTypeDef(TypedDict):
    sourceServerIDs: NotRequired[Sequence[str]]
    isArchived: NotRequired[bool]
    replicationTypes: NotRequired[Sequence[ReplicationTypeType]]
    lifeCycleStates: NotRequired[Sequence[LifeCycleStateType]]
    applicationIDs: NotRequired[Sequence[str]]


class DescribeVcenterClientsRequestTypeDef(TypedDict):
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class VcenterClientTypeDef(TypedDict):
    vcenterClientID: NotRequired[str]
    arn: NotRequired[str]
    hostname: NotRequired[str]
    vcenterUUID: NotRequired[str]
    datacenterName: NotRequired[str]
    lastSeenDatetime: NotRequired[str]
    sourceServerTags: NotRequired[dict[str, str]]
    tags: NotRequired[dict[str, str]]


class DisassociateApplicationsRequestTypeDef(TypedDict):
    waveID: str
    applicationIDs: Sequence[str]
    accountID: NotRequired[str]


class DisassociateSourceServersRequestTypeDef(TypedDict):
    applicationID: str
    sourceServerIDs: Sequence[str]
    accountID: NotRequired[str]


class DisconnectFromServiceRequestTypeDef(TypedDict):
    sourceServerID: str
    accountID: NotRequired[str]


DiskTypeDef = TypedDict(
    "DiskTypeDef",
    {
        "deviceName": NotRequired[str],
        "bytes": NotRequired[int],
    },
)


class EnrichmentSourceS3ConfigurationTypeDef(TypedDict):
    s3Bucket: str
    s3BucketOwner: str
    s3Key: str


class EnrichmentTargetS3ConfigurationTypeDef(TypedDict):
    s3Bucket: str
    s3BucketOwner: str
    s3Key: str


class ExportErrorDataTypeDef(TypedDict):
    rawError: NotRequired[str]


class ExportTaskSummaryTypeDef(TypedDict):
    serversCount: NotRequired[int]
    applicationsCount: NotRequired[int]
    wavesCount: NotRequired[int]


class FinalizeCutoverRequestTypeDef(TypedDict):
    sourceServerID: str
    accountID: NotRequired[str]


class FsxOntapConfigurationTypeDef(TypedDict):
    storageVirtualMachineId: str
    credentialsSecretArn: str


class GetLaunchConfigurationDefaultsRequestTypeDef(TypedDict):
    sourceServerID: str
    accountID: NotRequired[str]


class SourceServerVolumeConfigurationTypeDef(TypedDict):
    volumeType: NotRequired[VolumeTypeType]
    iops: NotRequired[int]
    throughput: NotRequired[int]
    volumeInitializationRate: NotRequired[int]
    deleteOnTermination: NotRequired[DeleteOnTerminationType]


class GetLaunchConfigurationRequestTypeDef(TypedDict):
    sourceServerID: str
    accountID: NotRequired[str]


class GetNetworkMigrationDefinitionRequestTypeDef(TypedDict):
    networkMigrationDefinitionID: str


class GetNetworkMigrationMapperSegmentConstructRequestTypeDef(TypedDict):
    networkMigrationDefinitionID: str
    networkMigrationExecutionID: str
    segmentID: str
    constructID: str


class GetReplicationConfigurationRequestTypeDef(TypedDict):
    sourceServerID: str
    accountID: NotRequired[str]


class IdentificationHintsTypeDef(TypedDict):
    fqdn: NotRequired[str]
    hostname: NotRequired[str]
    vmWareUuid: NotRequired[str]
    awsInstanceID: NotRequired[str]
    vmPath: NotRequired[str]


class ImportErrorDataTypeDef(TypedDict):
    sourceServerID: NotRequired[str]
    applicationID: NotRequired[str]
    waveID: NotRequired[str]
    ec2LaunchTemplateID: NotRequired[str]
    rowNumber: NotRequired[int]
    rawError: NotRequired[str]
    accountID: NotRequired[str]


class ImportTaskSummaryApplicationsTypeDef(TypedDict):
    createdCount: NotRequired[int]
    modifiedCount: NotRequired[int]


class ImportTaskSummaryServersTypeDef(TypedDict):
    createdCount: NotRequired[int]
    modifiedCount: NotRequired[int]


class ImportTaskSummaryWavesTypeDef(TypedDict):
    createdCount: NotRequired[int]
    modifiedCount: NotRequired[int]


class S3BucketSourceTypeDef(TypedDict):
    s3Bucket: str
    s3Key: str
    s3BucketOwner: NotRequired[str]


class InsightMessageTypeDef(TypedDict):
    code: NotRequired[str]
    message: NotRequired[str]
    topic: NotRequired[str]


class JobLogEventDataTypeDef(TypedDict):
    sourceServerID: NotRequired[str]
    conversionServerID: NotRequired[str]
    targetInstanceID: NotRequired[str]
    rawError: NotRequired[str]
    attemptCount: NotRequired[int]
    maxAttemptsCount: NotRequired[int]


LastKnownCheckTypeDef = TypedDict(
    "LastKnownCheckTypeDef",
    {
        "type": NotRequired[LastKnownCheckTypeType],
        "name": NotRequired[str],
        "status": NotRequired[LastKnownCheckStatusType],
        "error": NotRequired[str],
        "checkedAt": NotRequired[datetime],
    },
)


class LifeCycleLastCutoverFinalizedTypeDef(TypedDict):
    apiCallDateTime: NotRequired[str]


class LifeCycleLastCutoverInitiatedTypeDef(TypedDict):
    apiCallDateTime: NotRequired[str]
    jobID: NotRequired[str]


class LifeCycleLastCutoverRevertedTypeDef(TypedDict):
    apiCallDateTime: NotRequired[str]


class LifeCycleLastTestFinalizedTypeDef(TypedDict):
    apiCallDateTime: NotRequired[str]


class LifeCycleLastTestInitiatedTypeDef(TypedDict):
    apiCallDateTime: NotRequired[str]
    jobID: NotRequired[str]


class LifeCycleLastTestRevertedTypeDef(TypedDict):
    apiCallDateTime: NotRequired[str]


class ListApplicationsRequestFiltersTypeDef(TypedDict):
    applicationIDs: NotRequired[Sequence[str]]
    isArchived: NotRequired[bool]
    waveIDs: NotRequired[Sequence[str]]


class ListConnectorsRequestFiltersTypeDef(TypedDict):
    connectorIDs: NotRequired[Sequence[str]]


class ListExportErrorsRequestTypeDef(TypedDict):
    exportID: str
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListExportsRequestFiltersTypeDef(TypedDict):
    exportIDs: NotRequired[Sequence[str]]


class ListImportErrorsRequestTypeDef(TypedDict):
    importID: str
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListImportFileEnrichmentsFiltersTypeDef(TypedDict):
    jobIDs: NotRequired[Sequence[str]]


class ListImportsRequestFiltersTypeDef(TypedDict):
    importIDs: NotRequired[Sequence[str]]


class ListManagedAccountsRequestTypeDef(TypedDict):
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ManagedAccountTypeDef(TypedDict):
    accountId: NotRequired[str]


class ListNetworkMigrationAnalysesFiltersTypeDef(TypedDict):
    jobIDs: NotRequired[Sequence[str]]


class NetworkMigrationAnalysisJobDetailsTypeDef(TypedDict):
    jobID: NotRequired[str]
    networkMigrationExecutionID: NotRequired[str]
    networkMigrationDefinitionID: NotRequired[str]
    createdAt: NotRequired[datetime]
    endedAt: NotRequired[datetime]
    status: NotRequired[NetworkMigrationJobStatusType]
    statusDetails: NotRequired[str]


class ListNetworkMigrationAnalysisResultsFiltersTypeDef(TypedDict):
    vpcIDs: NotRequired[Sequence[str]]


class ListNetworkMigrationCodeGenerationSegmentsFiltersTypeDef(TypedDict):
    segmentIDs: NotRequired[Sequence[str]]


class ListNetworkMigrationCodeGenerationsFiltersTypeDef(TypedDict):
    jobIDs: NotRequired[Sequence[str]]


class ListNetworkMigrationDefinitionsRequestFiltersTypeDef(TypedDict):
    networkMigrationDefinitionIDs: NotRequired[Sequence[str]]


class NetworkMigrationDefinitionSummaryTypeDef(TypedDict):
    networkMigrationDefinitionID: NotRequired[str]
    name: NotRequired[str]
    sourceEnvironment: NotRequired[SourceEnvironmentType]
    arn: NotRequired[str]
    tags: NotRequired[dict[str, str]]
    scopeTags: NotRequired[dict[str, str]]
    definitionType: NotRequired[DefinitionTypeType]


class ListNetworkMigrationDeployedStacksRequestTypeDef(TypedDict):
    networkMigrationExecutionID: str
    networkMigrationDefinitionID: str
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListNetworkMigrationDeployerJobFiltersTypeDef(TypedDict):
    jobIDs: NotRequired[Sequence[str]]


class NetworkMigrationDeployerJobDetailsTypeDef(TypedDict):
    jobID: NotRequired[str]
    networkMigrationExecutionID: NotRequired[str]
    networkMigrationDefinitionID: NotRequired[str]
    createdAt: NotRequired[datetime]
    endedAt: NotRequired[datetime]
    status: NotRequired[NetworkMigrationJobStatusType]
    statusDetails: NotRequired[str]


class ListNetworkMigrationExecutionRequestFiltersTypeDef(TypedDict):
    networkMigrationExecutionIDs: NotRequired[Sequence[str]]
    networkMigrationExecutionStatuses: NotRequired[Sequence[ExecutionStatusType]]


class NetworkMigrationExecutionTypeDef(TypedDict):
    networkMigrationDefinitionID: NotRequired[str]
    networkMigrationExecutionID: NotRequired[str]
    status: NotRequired[ExecutionStatusType]
    stage: NotRequired[ExecutionStageType]
    activity: NotRequired[ExecutionStageActivityType]
    createdAt: NotRequired[datetime]
    updatedAt: NotRequired[datetime]
    tags: NotRequired[dict[str, str]]


class ListNetworkMigrationInsightsFiltersTypeDef(TypedDict):
    insightTypes: NotRequired[Sequence[InsightTypeType]]


class ListNetworkMigrationMapperSegmentConstructsFiltersTypeDef(TypedDict):
    constructIDs: NotRequired[Sequence[str]]
    constructTypes: NotRequired[Sequence[str]]


class ListNetworkMigrationMapperSegmentsFiltersTypeDef(TypedDict):
    segmentIDs: NotRequired[Sequence[str]]


class ListNetworkMigrationMappingUpdatesFiltersTypeDef(TypedDict):
    jobIDs: NotRequired[Sequence[str]]


class NetworkMigrationMappingUpdateJobDetailsTypeDef(TypedDict):
    jobID: NotRequired[str]
    networkMigrationExecutionID: NotRequired[str]
    networkMigrationDefinitionID: NotRequired[str]
    createdAt: NotRequired[datetime]
    endedAt: NotRequired[datetime]
    status: NotRequired[NetworkMigrationJobStatusType]
    statusDetails: NotRequired[str]


class ListNetworkMigrationMappingsFiltersTypeDef(TypedDict):
    jobIDs: NotRequired[Sequence[str]]


class NetworkMigrationMappingJobDetailsTypeDef(TypedDict):
    jobID: NotRequired[str]
    networkMigrationExecutionID: NotRequired[str]
    networkMigrationDefinitionID: NotRequired[str]
    createdAt: NotRequired[datetime]
    endedAt: NotRequired[datetime]
    status: NotRequired[NetworkMigrationJobStatusType]
    statusDetails: NotRequired[str]


class ListRemoteSourceActionInvocationResultsRequestTypeDef(TypedDict):
    sourceServerID: str
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]
    accountID: NotRequired[str]


class RemoteSourceActionInvocationResultTypeDef(TypedDict):
    remoteSourceActionID: NotRequired[str]
    connectorOwnerAccountID: NotRequired[str]
    status: NotRequired[RemoteSourceActionInvocationStatusType]
    startedAt: NotRequired[datetime]
    endedAt: NotRequired[datetime]


class ListRemoteSourceActionInvocationsRequestFiltersTypeDef(TypedDict):
    sourceServerArns: NotRequired[Sequence[str]]
    remoteSourceActionArns: NotRequired[Sequence[str]]
    statuses: NotRequired[Sequence[RemoteSourceActionInvocationStatusType]]


class RemoteSourceActionInvocationTypeDef(TypedDict):
    sourceServerArn: NotRequired[str]
    remoteSourceActionArn: NotRequired[str]
    ssmCommandInvocationID: NotRequired[str]
    status: NotRequired[RemoteSourceActionInvocationStatusType]
    startedAt: NotRequired[datetime]
    endedAt: NotRequired[datetime]


class ListRemoteSourceActionJobsRequestFiltersTypeDef(TypedDict):
    remoteSourceActionJobIDs: NotRequired[Sequence[str]]


class RemoteSourceActionJobTypeDef(TypedDict):
    remoteSourceActionJobID: NotRequired[str]
    arn: NotRequired[str]
    status: NotRequired[RemoteSourceActionJobStatusType]
    sourceServerArns: NotRequired[list[str]]
    remoteSourceActionArns: NotRequired[list[str]]
    connectorArn: NotRequired[str]
    startedAt: NotRequired[datetime]
    endedAt: NotRequired[datetime]
    statusReason: NotRequired[str]
    tags: NotRequired[dict[str, str]]


class ListRemoteSourceActionsRequestFiltersTypeDef(TypedDict):
    remoteSourceActionIDs: NotRequired[Sequence[str]]


class RemoteSourceActionTypeDef(TypedDict):
    remoteSourceActionID: NotRequired[str]
    arn: NotRequired[str]
    name: NotRequired[str]
    description: NotRequired[str]
    ssmParameterName: NotRequired[str]
    timeoutSeconds: NotRequired[int]
    operatingSystem: NotRequired[str]
    tags: NotRequired[dict[str, str]]


class SourceServerActionsRequestFiltersTypeDef(TypedDict):
    actionIDs: NotRequired[Sequence[str]]


class ListTagsForResourceRequestTypeDef(TypedDict):
    resourceArn: str


class TemplateActionsRequestFiltersTypeDef(TypedDict):
    actionIDs: NotRequired[Sequence[str]]


class ListWavesRequestFiltersTypeDef(TypedDict):
    waveIDs: NotRequired[Sequence[str]]
    isArchived: NotRequired[bool]


class MarkAsArchivedRequestTypeDef(TypedDict):
    sourceServerID: str
    accountID: NotRequired[str]


class MergeConstructTypeDef(TypedDict):
    segmentID: NotRequired[str]
    constructID: NotRequired[str]


class NetworkInterfaceTypeDef(TypedDict):
    macAddress: NotRequired[str]
    ips: NotRequired[list[str]]
    isPrimary: NotRequired[bool]


class NetworkMigrationAnalysisResultSourceTypeDef(TypedDict):
    vpcID: NotRequired[str]
    subnetID: NotRequired[str]


class NetworkMigrationAnalysisResultTargetTypeDef(TypedDict):
    vpcID: NotRequired[str]
    subnetID: NotRequired[str]


class S3ConfigurationTypeDef(TypedDict):
    s3Bucket: NotRequired[str]
    s3BucketOwner: NotRequired[str]
    s3Key: NotRequired[str]


class NetworkMigrationFailedResourceDetailsTypeDef(TypedDict):
    logicalID: NotRequired[str]
    status: NotRequired[NetworkMigrationFailedResourceStatusType]
    statusReason: NotRequired[str]


class OSTypeDef(TypedDict):
    fullString: NotRequired[str]


class SecurityGroupRuleConfigurationTypeDef(TypedDict):
    enableReferencing: NotRequired[bool]


class UpdateOperationTypeDef(TypedDict):
    name: NotRequired[str]
    excluded: NotRequired[bool]
    properties: NotRequired[Mapping[str, str]]


class PauseReplicationRequestTypeDef(TypedDict):
    sourceServerID: str
    accountID: NotRequired[str]


class SsmExternalParameterTypeDef(TypedDict):
    dynamicPath: NotRequired[str]


class SsmParameterStoreParameterTypeDef(TypedDict):
    parameterType: SsmParameterStoreParameterTypeType
    parameterName: str


class RemoveSourceServerActionRequestTypeDef(TypedDict):
    sourceServerID: str
    actionID: str
    accountID: NotRequired[str]


class RemoveTemplateActionRequestTypeDef(TypedDict):
    launchConfigurationTemplateID: str
    actionID: str


class ReplicationConfigurationReplicatedDiskTypeDef(TypedDict):
    deviceName: NotRequired[str]
    isBootDisk: NotRequired[bool]
    stagingDiskType: NotRequired[ReplicationConfigurationReplicatedDiskStagingDiskTypeType]
    iops: NotRequired[int]
    throughput: NotRequired[int]


class SubnetConfigurationTypeDef(TypedDict):
    availabilityZoneID: NotRequired[str]


class ResumeReplicationRequestTypeDef(TypedDict):
    sourceServerID: str
    accountID: NotRequired[str]


class RetryDataReplicationRequestTypeDef(TypedDict):
    sourceServerID: str
    accountID: NotRequired[str]


class SecurityGroupAssociationsOutputTypeDef(TypedDict):
    cidrs: NotRequired[list[str]]
    vmUUIDs: NotRequired[list[str]]
    userProvidedIDs: NotRequired[list[str]]


class SecurityGroupAssociationsTypeDef(TypedDict):
    cidrs: NotRequired[Sequence[str]]
    vmUUIDs: NotRequired[Sequence[str]]
    userProvidedIDs: NotRequired[Sequence[str]]


class SegmentCreateOperationTypeDef(TypedDict):
    name: str
    description: NotRequired[str]
    targetAccount: NotRequired[str]
    scopeTags: NotRequired[Mapping[str, str]]


class SegmentUpdateOperationTypeDef(TypedDict):
    name: NotRequired[str]
    description: NotRequired[str]
    targetAccount: NotRequired[str]
    scopeTags: NotRequired[Mapping[str, str]]


class SourceS3ConfigurationTypeDef(TypedDict):
    s3Bucket: str
    s3BucketOwner: str
    s3Key: str


class SourceServerConnectorActionTypeDef(TypedDict):
    credentialsSecretArn: NotRequired[str]
    connectorArn: NotRequired[str]


class SplitConstructTypeDef(TypedDict):
    cidrBlock: NotRequired[str]


class StartCutoverRequestTypeDef(TypedDict):
    sourceServerIDs: Sequence[str]
    tags: NotRequired[Mapping[str, str]]
    accountID: NotRequired[str]


class StartExportRequestTypeDef(TypedDict):
    s3Bucket: str
    s3Key: str
    s3BucketOwner: NotRequired[str]
    tags: NotRequired[Mapping[str, str]]


class StartNetworkMigrationAnalysisRequestTypeDef(TypedDict):
    networkMigrationExecutionID: str
    networkMigrationDefinitionID: str


class StartNetworkMigrationCodeGenerationRequestTypeDef(TypedDict):
    networkMigrationExecutionID: str
    networkMigrationDefinitionID: str
    codeGenerationOutputFormatTypes: NotRequired[Sequence[CodeGenerationOutputFormatTypeType]]


class StartNetworkMigrationDeploymentRequestTypeDef(TypedDict):
    networkMigrationExecutionID: str
    networkMigrationDefinitionID: str


class StartNetworkMigrationMappingRequestTypeDef(TypedDict):
    networkMigrationExecutionID: str
    networkMigrationDefinitionID: str
    securityGroupMappingStrategy: NotRequired[SecurityGroupMappingStrategyType]


class StartRemoteSourceActionJobRequestTypeDef(TypedDict):
    remoteSourceActionArns: Sequence[str]
    connectorArn: str
    sourceServerArns: Sequence[str]
    clientToken: NotRequired[str]
    tags: NotRequired[Mapping[str, str]]
    accountID: NotRequired[str]


class StartReplicationRequestTypeDef(TypedDict):
    sourceServerID: str
    accountID: NotRequired[str]


class StartTestRequestTypeDef(TypedDict):
    sourceServerIDs: Sequence[str]
    tags: NotRequired[Mapping[str, str]]
    accountID: NotRequired[str]


class StopReplicationRequestTypeDef(TypedDict):
    sourceServerID: str
    accountID: NotRequired[str]


class TagResourceRequestTypeDef(TypedDict):
    resourceArn: str
    tags: Mapping[str, str]


class TargetNetworkUpdateTypeDef(TypedDict):
    topology: NotRequired[TargetNetworkTopologyType]
    inboundCidr: NotRequired[str]
    outboundCidr: NotRequired[str]
    inspectionCidr: NotRequired[str]


class TargetS3ConfigurationUpdateTypeDef(TypedDict):
    s3Bucket: NotRequired[str]
    s3BucketOwner: NotRequired[str]


class TerminateTargetInstancesRequestTypeDef(TypedDict):
    sourceServerIDs: Sequence[str]
    tags: NotRequired[Mapping[str, str]]
    accountID: NotRequired[str]


class UnarchiveApplicationRequestTypeDef(TypedDict):
    applicationID: str
    accountID: NotRequired[str]


class UnarchiveWaveRequestTypeDef(TypedDict):
    waveID: str
    accountID: NotRequired[str]


class UntagResourceRequestTypeDef(TypedDict):
    resourceArn: str
    tagKeys: Sequence[str]


class UpdateApplicationRequestTypeDef(TypedDict):
    applicationID: str
    name: NotRequired[str]
    description: NotRequired[str]
    accountID: NotRequired[str]


class UpdateNetworkMigrationMapperSegmentRequestTypeDef(TypedDict):
    networkMigrationDefinitionID: str
    networkMigrationExecutionID: str
    segmentID: str
    scopeTags: NotRequired[Mapping[str, str]]


class UpdateRemoteSourceActionRequestTypeDef(TypedDict):
    remoteSourceActionID: str
    name: NotRequired[str]
    description: NotRequired[str]
    ssmParameterName: NotRequired[str]
    timeoutSeconds: NotRequired[int]
    operatingSystem: NotRequired[str]
    accountID: NotRequired[str]


class UpdateSourceServerReplicationTypeRequestTypeDef(TypedDict):
    sourceServerID: str
    replicationType: ReplicationTypeType
    accountID: NotRequired[str]


class UpdateWaveRequestTypeDef(TypedDict):
    waveID: str
    name: NotRequired[str]
    description: NotRequired[str]
    accountID: NotRequired[str]


class WaveAggregatedStatusTypeDef(TypedDict):
    lastUpdateDateTime: NotRequired[str]
    replicationStartedDateTime: NotRequired[str]
    healthStatus: NotRequired[WaveHealthStatusType]
    progressStatus: NotRequired[WaveProgressStatusType]
    totalApplications: NotRequired[int]


class ApplicationTypeDef(TypedDict):
    applicationID: NotRequired[str]
    arn: NotRequired[str]
    name: NotRequired[str]
    description: NotRequired[str]
    isArchived: NotRequired[bool]
    applicationAggregatedStatus: NotRequired[ApplicationAggregatedStatusTypeDef]
    creationDateTime: NotRequired[str]
    lastModifiedDateTime: NotRequired[str]
    tags: NotRequired[dict[str, str]]
    waveID: NotRequired[str]


class ApplicationResponseTypeDef(TypedDict):
    applicationID: str
    arn: str
    name: str
    description: str
    isArchived: bool
    applicationAggregatedStatus: ApplicationAggregatedStatusTypeDef
    creationDateTime: str
    lastModifiedDateTime: str
    tags: dict[str, str]
    waveID: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateRemoteSourceActionResponseTypeDef(TypedDict):
    remoteSourceActionID: str
    arn: str
    name: str
    description: str
    ssmParameterName: str
    timeoutSeconds: int
    operatingSystem: str
    tags: dict[str, str]
    ResponseMetadata: ResponseMetadataTypeDef


class EmptyResponseMetadataTypeDef(TypedDict):
    ResponseMetadata: ResponseMetadataTypeDef


class ListTagsForResourceResponseTypeDef(TypedDict):
    tags: dict[str, str]
    ResponseMetadata: ResponseMetadataTypeDef


class StartImportFileEnrichmentResponseTypeDef(TypedDict):
    jobID: str
    ResponseMetadata: ResponseMetadataTypeDef


class StartNetworkMigrationAnalysisResponseTypeDef(TypedDict):
    jobID: str
    ResponseMetadata: ResponseMetadataTypeDef


class StartNetworkMigrationCodeGenerationResponseTypeDef(TypedDict):
    jobID: str
    ResponseMetadata: ResponseMetadataTypeDef


class StartNetworkMigrationDeployerJobResponseTypeDef(TypedDict):
    jobID: str
    ResponseMetadata: ResponseMetadataTypeDef


class StartNetworkMigrationMappingResponseTypeDef(TypedDict):
    jobID: str
    ResponseMetadata: ResponseMetadataTypeDef


class StartNetworkMigrationMappingUpdateResponseTypeDef(TypedDict):
    jobID: str
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateRemoteSourceActionResponseTypeDef(TypedDict):
    remoteSourceActionID: str
    arn: str
    name: str
    description: str
    ssmParameterName: str
    timeoutSeconds: int
    operatingSystem: str
    tags: dict[str, str]
    ResponseMetadata: ResponseMetadataTypeDef


class ChangeServerLifeCycleStateRequestTypeDef(TypedDict):
    sourceServerID: str
    lifeCycle: ChangeServerLifeCycleStateSourceServerLifecycleTypeDef
    accountID: NotRequired[str]


class NetworkMigrationCodeGenerationJobDetailsTypeDef(TypedDict):
    jobID: NotRequired[str]
    networkMigrationExecutionID: NotRequired[str]
    networkMigrationDefinitionID: NotRequired[str]
    createdAt: NotRequired[datetime]
    endedAt: NotRequired[datetime]
    status: NotRequired[NetworkMigrationJobStatusType]
    statusDetails: NotRequired[str]
    codeGenerationOutputFormatStatusDetailsMap: NotRequired[
        dict[CodeGenerationOutputFormatTypeType, CodeGenerationOutputFormatStatusDetailsTypeDef]
    ]


class ConnectorResponseTypeDef(TypedDict):
    connectorID: str
    name: str
    ssmInstanceID: str
    arn: str
    tags: dict[str, str]
    ssmCommandConfig: ConnectorSsmCommandConfigTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ConnectorTypeDef(TypedDict):
    connectorID: NotRequired[str]
    name: NotRequired[str]
    ssmInstanceID: NotRequired[str]
    arn: NotRequired[str]
    tags: NotRequired[dict[str, str]]
    ssmCommandConfig: NotRequired[ConnectorSsmCommandConfigTypeDef]


class CreateConnectorRequestTypeDef(TypedDict):
    name: str
    ssmInstanceID: str
    tags: NotRequired[Mapping[str, str]]
    ssmCommandConfig: NotRequired[ConnectorSsmCommandConfigTypeDef]


class UpdateConnectorRequestTypeDef(TypedDict):
    connectorID: str
    name: NotRequired[str]
    ssmCommandConfig: NotRequired[ConnectorSsmCommandConfigTypeDef]


class DataReplicationInitiationTypeDef(TypedDict):
    startDateTime: NotRequired[str]
    nextAttemptDateTime: NotRequired[str]
    steps: NotRequired[list[DataReplicationInitiationStepTypeDef]]


class DescribeJobLogItemsRequestPaginateTypeDef(TypedDict):
    jobID: str
    accountID: NotRequired[str]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class DescribeLaunchConfigurationTemplatesRequestPaginateTypeDef(TypedDict):
    launchConfigurationTemplateIDs: NotRequired[Sequence[str]]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class DescribeReplicationConfigurationTemplatesRequestPaginateTypeDef(TypedDict):
    replicationConfigurationTemplateIDs: NotRequired[Sequence[str]]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class DescribeVcenterClientsRequestPaginateTypeDef(TypedDict):
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListExportErrorsRequestPaginateTypeDef(TypedDict):
    exportID: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListImportErrorsRequestPaginateTypeDef(TypedDict):
    importID: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListManagedAccountsRequestPaginateTypeDef(TypedDict):
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListNetworkMigrationDeployedStacksRequestPaginateTypeDef(TypedDict):
    networkMigrationExecutionID: str
    networkMigrationDefinitionID: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListRemoteSourceActionInvocationResultsRequestPaginateTypeDef(TypedDict):
    sourceServerID: str
    accountID: NotRequired[str]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class DescribeJobsRequestPaginateTypeDef(TypedDict):
    filters: NotRequired[DescribeJobsRequestFiltersTypeDef]
    accountID: NotRequired[str]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class DescribeJobsRequestTypeDef(TypedDict):
    filters: NotRequired[DescribeJobsRequestFiltersTypeDef]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]
    accountID: NotRequired[str]


class DescribeSourceServersRequestPaginateTypeDef(TypedDict):
    filters: NotRequired[DescribeSourceServersRequestFiltersTypeDef]
    accountID: NotRequired[str]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class DescribeSourceServersRequestTypeDef(TypedDict):
    filters: NotRequired[DescribeSourceServersRequestFiltersTypeDef]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]
    accountID: NotRequired[str]


class DescribeVcenterClientsResponseTypeDef(TypedDict):
    items: list[VcenterClientTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ImportFileEnrichmentTypeDef(TypedDict):
    jobID: NotRequired[str]
    createdAt: NotRequired[datetime]
    endedAt: NotRequired[datetime]
    status: NotRequired[ImportFileEnrichmentStatusType]
    statusDetails: NotRequired[str]
    checksum: NotRequired[ChecksumTypeDef]
    s3BucketTarget: NotRequired[EnrichmentTargetS3ConfigurationTypeDef]


class StartImportFileEnrichmentRequestTypeDef(TypedDict):
    s3BucketSource: EnrichmentSourceS3ConfigurationTypeDef
    s3BucketTarget: EnrichmentTargetS3ConfigurationTypeDef
    clientToken: NotRequired[str]
    ipAssignmentStrategy: NotRequired[IpAssignmentStrategyType]


class ExportTaskErrorTypeDef(TypedDict):
    errorDateTime: NotRequired[str]
    errorData: NotRequired[ExportErrorDataTypeDef]


class ExportTaskTypeDef(TypedDict):
    exportID: NotRequired[str]
    arn: NotRequired[str]
    s3Bucket: NotRequired[str]
    s3Key: NotRequired[str]
    s3BucketOwner: NotRequired[str]
    creationDateTime: NotRequired[str]
    endDateTime: NotRequired[str]
    status: NotRequired[ExportStatusType]
    progressPercentage: NotRequired[float]
    summary: NotRequired[ExportTaskSummaryTypeDef]
    tags: NotRequired[dict[str, str]]


class StorageConfigurationTypeDef(TypedDict):
    storageType: StorageTypeType
    fsxOntapConfiguration: NotRequired[FsxOntapConfigurationTypeDef]


class GetLaunchConfigurationDefaultsResponseTypeDef(TypedDict):
    sourceServerID: str
    smallVolumeMaxSize: int
    smallVolumeConfiguration: SourceServerVolumeConfigurationTypeDef
    largeVolumeConfiguration: SourceServerVolumeConfigurationTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateLaunchConfigurationDefaultsRequestTypeDef(TypedDict):
    sourceServerID: str
    accountID: NotRequired[str]
    smallVolumeMaxSize: NotRequired[int]
    smallVolumeConfiguration: NotRequired[SourceServerVolumeConfigurationTypeDef]
    largeVolumeConfiguration: NotRequired[SourceServerVolumeConfigurationTypeDef]


class UpdateLaunchConfigurationDefaultsResponseTypeDef(TypedDict):
    sourceServerID: str
    smallVolumeMaxSize: int
    smallVolumeConfiguration: SourceServerVolumeConfigurationTypeDef
    largeVolumeConfiguration: SourceServerVolumeConfigurationTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ImportTaskErrorTypeDef(TypedDict):
    errorDateTime: NotRequired[str]
    errorType: NotRequired[ImportErrorTypeType]
    errorData: NotRequired[ImportErrorDataTypeDef]


class ImportTaskSummaryTypeDef(TypedDict):
    waves: NotRequired[ImportTaskSummaryWavesTypeDef]
    applications: NotRequired[ImportTaskSummaryApplicationsTypeDef]
    servers: NotRequired[ImportTaskSummaryServersTypeDef]


class StartImportRequestTypeDef(TypedDict):
    s3BucketSource: S3BucketSourceTypeDef
    clientToken: NotRequired[str]
    tags: NotRequired[Mapping[str, str]]


class NetworkMigrationInsightTypeDef(TypedDict):
    networkMigrationDefinitionID: NotRequired[str]
    networkMigrationExecutionID: NotRequired[str]
    producerID: NotRequired[str]
    producerType: NotRequired[InsightProducerTypeType]
    producerName: NotRequired[InsightProducerNameType]
    segmentID: NotRequired[str]
    constructID: NotRequired[str]
    insightID: NotRequired[str]
    insightLevel: NotRequired[InsightLevelType]
    insightType: NotRequired[InsightTypeType]
    insightMessage: NotRequired[InsightMessageTypeDef]
    createdAt: NotRequired[datetime]


class JobLogTypeDef(TypedDict):
    logDateTime: NotRequired[str]
    event: NotRequired[JobLogEventType]
    eventData: NotRequired[JobLogEventDataTypeDef]


class LaunchedInstanceTypeDef(TypedDict):
    ec2InstanceID: NotRequired[str]
    jobID: NotRequired[str]
    firstBoot: NotRequired[FirstBootType]
    lastKnownChecks: NotRequired[list[LastKnownCheckTypeDef]]
    lastKnownFsxChecksStatus: NotRequired[LastKnownCheckStatusType]


class LifeCycleLastCutoverTypeDef(TypedDict):
    initiated: NotRequired[LifeCycleLastCutoverInitiatedTypeDef]
    reverted: NotRequired[LifeCycleLastCutoverRevertedTypeDef]
    finalized: NotRequired[LifeCycleLastCutoverFinalizedTypeDef]


class LifeCycleLastTestTypeDef(TypedDict):
    initiated: NotRequired[LifeCycleLastTestInitiatedTypeDef]
    reverted: NotRequired[LifeCycleLastTestRevertedTypeDef]
    finalized: NotRequired[LifeCycleLastTestFinalizedTypeDef]


class ListApplicationsRequestPaginateTypeDef(TypedDict):
    filters: NotRequired[ListApplicationsRequestFiltersTypeDef]
    accountID: NotRequired[str]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListApplicationsRequestTypeDef(TypedDict):
    filters: NotRequired[ListApplicationsRequestFiltersTypeDef]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]
    accountID: NotRequired[str]


class ListConnectorsRequestPaginateTypeDef(TypedDict):
    filters: NotRequired[ListConnectorsRequestFiltersTypeDef]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListConnectorsRequestTypeDef(TypedDict):
    filters: NotRequired[ListConnectorsRequestFiltersTypeDef]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListExportsRequestPaginateTypeDef(TypedDict):
    filters: NotRequired[ListExportsRequestFiltersTypeDef]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListExportsRequestTypeDef(TypedDict):
    filters: NotRequired[ListExportsRequestFiltersTypeDef]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListImportFileEnrichmentsRequestPaginateTypeDef(TypedDict):
    filters: NotRequired[ListImportFileEnrichmentsFiltersTypeDef]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListImportFileEnrichmentsRequestTypeDef(TypedDict):
    filters: NotRequired[ListImportFileEnrichmentsFiltersTypeDef]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListImportsRequestPaginateTypeDef(TypedDict):
    filters: NotRequired[ListImportsRequestFiltersTypeDef]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListImportsRequestTypeDef(TypedDict):
    filters: NotRequired[ListImportsRequestFiltersTypeDef]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListManagedAccountsResponseTypeDef(TypedDict):
    items: list[ManagedAccountTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListNetworkMigrationAnalysesRequestPaginateTypeDef(TypedDict):
    networkMigrationExecutionID: str
    networkMigrationDefinitionID: str
    filters: NotRequired[ListNetworkMigrationAnalysesFiltersTypeDef]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListNetworkMigrationAnalysesRequestTypeDef(TypedDict):
    networkMigrationExecutionID: str
    networkMigrationDefinitionID: str
    filters: NotRequired[ListNetworkMigrationAnalysesFiltersTypeDef]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListNetworkMigrationAnalysesResponseTypeDef(TypedDict):
    items: list[NetworkMigrationAnalysisJobDetailsTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListNetworkMigrationAnalysisResultsRequestPaginateTypeDef(TypedDict):
    networkMigrationExecutionID: str
    networkMigrationDefinitionID: str
    filters: NotRequired[ListNetworkMigrationAnalysisResultsFiltersTypeDef]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListNetworkMigrationAnalysisResultsRequestTypeDef(TypedDict):
    networkMigrationExecutionID: str
    networkMigrationDefinitionID: str
    filters: NotRequired[ListNetworkMigrationAnalysisResultsFiltersTypeDef]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListNetworkMigrationCodeGenerationSegmentsRequestPaginateTypeDef(TypedDict):
    networkMigrationExecutionID: str
    networkMigrationDefinitionID: str
    filters: NotRequired[ListNetworkMigrationCodeGenerationSegmentsFiltersTypeDef]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListNetworkMigrationCodeGenerationSegmentsRequestTypeDef(TypedDict):
    networkMigrationExecutionID: str
    networkMigrationDefinitionID: str
    filters: NotRequired[ListNetworkMigrationCodeGenerationSegmentsFiltersTypeDef]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListNetworkMigrationCodeGenerationsRequestPaginateTypeDef(TypedDict):
    networkMigrationExecutionID: str
    networkMigrationDefinitionID: str
    filters: NotRequired[ListNetworkMigrationCodeGenerationsFiltersTypeDef]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListNetworkMigrationCodeGenerationsRequestTypeDef(TypedDict):
    networkMigrationExecutionID: str
    networkMigrationDefinitionID: str
    filters: NotRequired[ListNetworkMigrationCodeGenerationsFiltersTypeDef]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListNetworkMigrationDefinitionsRequestPaginateTypeDef(TypedDict):
    filters: NotRequired[ListNetworkMigrationDefinitionsRequestFiltersTypeDef]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListNetworkMigrationDefinitionsRequestTypeDef(TypedDict):
    filters: NotRequired[ListNetworkMigrationDefinitionsRequestFiltersTypeDef]
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]


class ListNetworkMigrationDefinitionsResponseTypeDef(TypedDict):
    items: list[NetworkMigrationDefinitionSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListNetworkMigrationDeploymentsRequestPaginateTypeDef(TypedDict):
    networkMigrationExecutionID: str
    networkMigrationDefinitionID: str
    filters: NotRequired[ListNetworkMigrationDeployerJobFiltersTypeDef]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListNetworkMigrationDeploymentsRequestTypeDef(TypedDict):
    networkMigrationExecutionID: str
    networkMigrationDefinitionID: str
    filters: NotRequired[ListNetworkMigrationDeployerJobFiltersTypeDef]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListNetworkMigrationDeployerJobResponseTypeDef(TypedDict):
    items: list[NetworkMigrationDeployerJobDetailsTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListNetworkMigrationExecutionsRequestPaginateTypeDef(TypedDict):
    networkMigrationDefinitionID: str
    filters: NotRequired[ListNetworkMigrationExecutionRequestFiltersTypeDef]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListNetworkMigrationExecutionsRequestTypeDef(TypedDict):
    networkMigrationDefinitionID: str
    filters: NotRequired[ListNetworkMigrationExecutionRequestFiltersTypeDef]
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]


class ListNetworkMigrationExecutionsResponseTypeDef(TypedDict):
    items: list[NetworkMigrationExecutionTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListNetworkMigrationInsightsRequestPaginateTypeDef(TypedDict):
    networkMigrationDefinitionID: str
    networkMigrationExecutionID: NotRequired[str]
    producerID: NotRequired[str]
    segmentID: NotRequired[str]
    constructID: NotRequired[str]
    filters: NotRequired[ListNetworkMigrationInsightsFiltersTypeDef]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListNetworkMigrationInsightsRequestTypeDef(TypedDict):
    networkMigrationDefinitionID: str
    networkMigrationExecutionID: NotRequired[str]
    producerID: NotRequired[str]
    segmentID: NotRequired[str]
    constructID: NotRequired[str]
    filters: NotRequired[ListNetworkMigrationInsightsFiltersTypeDef]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListNetworkMigrationMapperSegmentConstructsRequestPaginateTypeDef(TypedDict):
    networkMigrationExecutionID: str
    networkMigrationDefinitionID: str
    segmentID: str
    filters: NotRequired[ListNetworkMigrationMapperSegmentConstructsFiltersTypeDef]
    includeEnrichedProperties: NotRequired[bool]
    includeConfiguration: NotRequired[bool]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListNetworkMigrationMapperSegmentConstructsRequestTypeDef(TypedDict):
    networkMigrationExecutionID: str
    networkMigrationDefinitionID: str
    segmentID: str
    filters: NotRequired[ListNetworkMigrationMapperSegmentConstructsFiltersTypeDef]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]
    includeEnrichedProperties: NotRequired[bool]
    includeConfiguration: NotRequired[bool]


class ListNetworkMigrationMapperSegmentsRequestPaginateTypeDef(TypedDict):
    networkMigrationExecutionID: str
    networkMigrationDefinitionID: str
    filters: NotRequired[ListNetworkMigrationMapperSegmentsFiltersTypeDef]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListNetworkMigrationMapperSegmentsRequestTypeDef(TypedDict):
    networkMigrationExecutionID: str
    networkMigrationDefinitionID: str
    filters: NotRequired[ListNetworkMigrationMapperSegmentsFiltersTypeDef]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListNetworkMigrationMappingUpdatesRequestPaginateTypeDef(TypedDict):
    networkMigrationExecutionID: str
    networkMigrationDefinitionID: str
    filters: NotRequired[ListNetworkMigrationMappingUpdatesFiltersTypeDef]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListNetworkMigrationMappingUpdatesRequestTypeDef(TypedDict):
    networkMigrationExecutionID: str
    networkMigrationDefinitionID: str
    filters: NotRequired[ListNetworkMigrationMappingUpdatesFiltersTypeDef]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListNetworkMigrationMappingUpdatesResponseTypeDef(TypedDict):
    items: list[NetworkMigrationMappingUpdateJobDetailsTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListNetworkMigrationMappingsRequestPaginateTypeDef(TypedDict):
    networkMigrationExecutionID: str
    networkMigrationDefinitionID: str
    filters: NotRequired[ListNetworkMigrationMappingsFiltersTypeDef]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListNetworkMigrationMappingsRequestTypeDef(TypedDict):
    networkMigrationExecutionID: str
    networkMigrationDefinitionID: str
    filters: NotRequired[ListNetworkMigrationMappingsFiltersTypeDef]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListNetworkMigrationMappingsResponseTypeDef(TypedDict):
    items: list[NetworkMigrationMappingJobDetailsTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListRemoteSourceActionInvocationResultsResponseTypeDef(TypedDict):
    items: list[RemoteSourceActionInvocationResultTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListRemoteSourceActionInvocationsRequestPaginateTypeDef(TypedDict):
    remoteSourceActionJobID: str
    filters: NotRequired[ListRemoteSourceActionInvocationsRequestFiltersTypeDef]
    accountID: NotRequired[str]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListRemoteSourceActionInvocationsRequestTypeDef(TypedDict):
    remoteSourceActionJobID: str
    filters: NotRequired[ListRemoteSourceActionInvocationsRequestFiltersTypeDef]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]
    accountID: NotRequired[str]


class ListRemoteSourceActionInvocationsResponseTypeDef(TypedDict):
    items: list[RemoteSourceActionInvocationTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListRemoteSourceActionJobsRequestPaginateTypeDef(TypedDict):
    filters: NotRequired[ListRemoteSourceActionJobsRequestFiltersTypeDef]
    accountID: NotRequired[str]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListRemoteSourceActionJobsRequestTypeDef(TypedDict):
    filters: NotRequired[ListRemoteSourceActionJobsRequestFiltersTypeDef]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]
    accountID: NotRequired[str]


class ListRemoteSourceActionJobsResponseTypeDef(TypedDict):
    items: list[RemoteSourceActionJobTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class StartRemoteSourceActionJobResponseTypeDef(TypedDict):
    remoteSourceActionJob: RemoteSourceActionJobTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ListRemoteSourceActionsRequestPaginateTypeDef(TypedDict):
    filters: NotRequired[ListRemoteSourceActionsRequestFiltersTypeDef]
    accountID: NotRequired[str]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListRemoteSourceActionsRequestTypeDef(TypedDict):
    filters: NotRequired[ListRemoteSourceActionsRequestFiltersTypeDef]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]
    accountID: NotRequired[str]


class ListRemoteSourceActionsResponseTypeDef(TypedDict):
    items: list[RemoteSourceActionTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListSourceServerActionsRequestPaginateTypeDef(TypedDict):
    sourceServerID: str
    filters: NotRequired[SourceServerActionsRequestFiltersTypeDef]
    accountID: NotRequired[str]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListSourceServerActionsRequestTypeDef(TypedDict):
    sourceServerID: str
    filters: NotRequired[SourceServerActionsRequestFiltersTypeDef]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]
    accountID: NotRequired[str]


class ListTemplateActionsRequestPaginateTypeDef(TypedDict):
    launchConfigurationTemplateID: str
    filters: NotRequired[TemplateActionsRequestFiltersTypeDef]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListTemplateActionsRequestTypeDef(TypedDict):
    launchConfigurationTemplateID: str
    filters: NotRequired[TemplateActionsRequestFiltersTypeDef]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListWavesRequestPaginateTypeDef(TypedDict):
    filters: NotRequired[ListWavesRequestFiltersTypeDef]
    accountID: NotRequired[str]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListWavesRequestTypeDef(TypedDict):
    filters: NotRequired[ListWavesRequestFiltersTypeDef]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]
    accountID: NotRequired[str]


class MergeOperationTypeDef(TypedDict):
    mergeConstructs: NotRequired[Sequence[MergeConstructTypeDef]]


class NetworkMigrationAnalysisResultTypeDef(TypedDict):
    jobID: NotRequired[str]
    networkMigrationExecutionID: NotRequired[str]
    networkMigrationDefinitionID: NotRequired[str]
    analyzerType: NotRequired[Literal["REACHABILITY_ANALYZER"]]
    source: NotRequired[NetworkMigrationAnalysisResultSourceTypeDef]
    target: NotRequired[NetworkMigrationAnalysisResultTargetTypeDef]
    status: NotRequired[NetworkMigrationAnalysisResultStatusType]
    analysisResult: NotRequired[str]


class NetworkMigrationCodeGenerationArtifactTypeDef(TypedDict):
    artifactID: NotRequired[str]
    artifactType: NotRequired[NetworkMigrationCodeGenerationArtifactTypeType]
    artifactSubType: NotRequired[NetworkMigrationCodeGenerationArtifactSubTypeType]
    logicalID: NotRequired[str]
    outputS3Configuration: NotRequired[S3ConfigurationTypeDef]
    checksum: NotRequired[ChecksumTypeDef]
    createdAt: NotRequired[datetime]


class NetworkMigrationMapperSegmentResponseTypeDef(TypedDict):
    jobID: str
    networkMigrationExecutionID: str
    networkMigrationDefinitionID: str
    segmentID: str
    segmentType: NetworkMigrationMapperSegmentTypeType
    name: str
    description: str
    logicalID: str
    checksum: ChecksumTypeDef
    outputS3Configuration: S3ConfigurationTypeDef
    createdAt: datetime
    updatedAt: datetime
    scopeTags: dict[str, str]
    targetAccount: str
    referencedSegments: list[str]
    ResponseMetadata: ResponseMetadataTypeDef


class NetworkMigrationMapperSegmentTypeDef(TypedDict):
    jobID: NotRequired[str]
    networkMigrationExecutionID: NotRequired[str]
    networkMigrationDefinitionID: NotRequired[str]
    segmentID: NotRequired[str]
    segmentType: NotRequired[NetworkMigrationMapperSegmentTypeType]
    name: NotRequired[str]
    description: NotRequired[str]
    logicalID: NotRequired[str]
    checksum: NotRequired[ChecksumTypeDef]
    outputS3Configuration: NotRequired[S3ConfigurationTypeDef]
    createdAt: NotRequired[datetime]
    updatedAt: NotRequired[datetime]
    scopeTags: NotRequired[dict[str, str]]
    targetAccount: NotRequired[str]
    referencedSegments: NotRequired[list[str]]


class NetworkMigrationDeployedStackDetailsTypeDef(TypedDict):
    status: NotRequired[NetworkMigrationDeployedStackStatusType]
    stackPhysicalID: NotRequired[str]
    stackLogicalID: NotRequired[str]
    segmentID: NotRequired[str]
    targetAccount: NotRequired[str]
    failedResources: NotRequired[list[NetworkMigrationFailedResourceDetailsTypeDef]]


class SourcePropertiesTypeDef(TypedDict):
    lastUpdatedDateTime: NotRequired[str]
    recommendedInstanceType: NotRequired[str]
    identificationHints: NotRequired[IdentificationHintsTypeDef]
    networkInterfaces: NotRequired[list[NetworkInterfaceTypeDef]]
    disks: NotRequired[list[DiskTypeDef]]
    cpus: NotRequired[list[CPUTypeDef]]
    ramBytes: NotRequired[int]
    os: NotRequired[OSTypeDef]


class PutSourceServerActionRequestTypeDef(TypedDict):
    sourceServerID: str
    actionName: str
    documentIdentifier: str
    order: int
    actionID: str
    documentVersion: NotRequired[str]
    active: NotRequired[bool]
    timeoutSeconds: NotRequired[int]
    mustSucceedForCutover: NotRequired[bool]
    parameters: NotRequired[Mapping[str, Sequence[SsmParameterStoreParameterTypeDef]]]
    externalParameters: NotRequired[Mapping[str, SsmExternalParameterTypeDef]]
    description: NotRequired[str]
    category: NotRequired[ActionCategoryType]
    accountID: NotRequired[str]


class PutTemplateActionRequestTypeDef(TypedDict):
    launchConfigurationTemplateID: str
    actionName: str
    documentIdentifier: str
    order: int
    actionID: str
    documentVersion: NotRequired[str]
    active: NotRequired[bool]
    timeoutSeconds: NotRequired[int]
    mustSucceedForCutover: NotRequired[bool]
    parameters: NotRequired[Mapping[str, Sequence[SsmParameterStoreParameterTypeDef]]]
    operatingSystem: NotRequired[str]
    externalParameters: NotRequired[Mapping[str, SsmExternalParameterTypeDef]]
    description: NotRequired[str]
    category: NotRequired[ActionCategoryType]


class SourceServerActionDocumentResponseTypeDef(TypedDict):
    actionID: str
    actionName: str
    documentIdentifier: str
    order: int
    documentVersion: str
    active: bool
    timeoutSeconds: int
    mustSucceedForCutover: bool
    parameters: dict[str, list[SsmParameterStoreParameterTypeDef]]
    externalParameters: dict[str, SsmExternalParameterTypeDef]
    description: str
    category: ActionCategoryType
    ResponseMetadata: ResponseMetadataTypeDef


class SourceServerActionDocumentTypeDef(TypedDict):
    actionID: NotRequired[str]
    actionName: NotRequired[str]
    documentIdentifier: NotRequired[str]
    order: NotRequired[int]
    documentVersion: NotRequired[str]
    active: NotRequired[bool]
    timeoutSeconds: NotRequired[int]
    mustSucceedForCutover: NotRequired[bool]
    parameters: NotRequired[dict[str, list[SsmParameterStoreParameterTypeDef]]]
    externalParameters: NotRequired[dict[str, SsmExternalParameterTypeDef]]
    description: NotRequired[str]
    category: NotRequired[ActionCategoryType]


class SsmDocumentOutputTypeDef(TypedDict):
    actionName: str
    ssmDocumentName: str
    timeoutSeconds: NotRequired[int]
    mustSucceedForCutover: NotRequired[bool]
    parameters: NotRequired[dict[str, list[SsmParameterStoreParameterTypeDef]]]
    externalParameters: NotRequired[dict[str, SsmExternalParameterTypeDef]]


class SsmDocumentTypeDef(TypedDict):
    actionName: str
    ssmDocumentName: str
    timeoutSeconds: NotRequired[int]
    mustSucceedForCutover: NotRequired[bool]
    parameters: NotRequired[Mapping[str, Sequence[SsmParameterStoreParameterTypeDef]]]
    externalParameters: NotRequired[Mapping[str, SsmExternalParameterTypeDef]]


class TemplateActionDocumentResponseTypeDef(TypedDict):
    actionID: str
    actionName: str
    documentIdentifier: str
    order: int
    documentVersion: str
    active: bool
    timeoutSeconds: int
    mustSucceedForCutover: bool
    parameters: dict[str, list[SsmParameterStoreParameterTypeDef]]
    operatingSystem: str
    externalParameters: dict[str, SsmExternalParameterTypeDef]
    description: str
    category: ActionCategoryType
    ResponseMetadata: ResponseMetadataTypeDef


class TemplateActionDocumentTypeDef(TypedDict):
    actionID: NotRequired[str]
    actionName: NotRequired[str]
    documentIdentifier: NotRequired[str]
    order: NotRequired[int]
    documentVersion: NotRequired[str]
    active: NotRequired[bool]
    timeoutSeconds: NotRequired[int]
    mustSucceedForCutover: NotRequired[bool]
    parameters: NotRequired[dict[str, list[SsmParameterStoreParameterTypeDef]]]
    operatingSystem: NotRequired[str]
    externalParameters: NotRequired[dict[str, SsmExternalParameterTypeDef]]
    description: NotRequired[str]
    category: NotRequired[ActionCategoryType]


class ResourceConfigurationTypeDef(TypedDict):
    subnet: NotRequired[SubnetConfigurationTypeDef]


class SecurityGroupConfigurationOutputTypeDef(TypedDict):
    associations: NotRequired[SecurityGroupAssociationsOutputTypeDef]


SecurityGroupAssociationsUnionTypeDef = Union[
    SecurityGroupAssociationsTypeDef, SecurityGroupAssociationsOutputTypeDef
]


class SegmentOperationTypeDef(TypedDict):
    create: NotRequired[SegmentCreateOperationTypeDef]
    update: NotRequired[SegmentUpdateOperationTypeDef]
    delete: NotRequired[Mapping[str, Any]]


class SourceConfigurationTypeDef(TypedDict):
    sourceEnvironment: SourceEnvironmentType
    sourceS3Configuration: SourceS3ConfigurationTypeDef


class UpdateSourceServerRequestTypeDef(TypedDict):
    sourceServerID: str
    accountID: NotRequired[str]
    connectorAction: NotRequired[SourceServerConnectorActionTypeDef]
    userProvidedID: NotRequired[str]
    fqdnForActionFramework: NotRequired[str]
    platform: NotRequired[str]


class SplitOperationTypeDef(TypedDict):
    splitConstructs: NotRequired[Sequence[SplitConstructTypeDef]]


class WaveResponseTypeDef(TypedDict):
    waveID: str
    arn: str
    name: str
    description: str
    isArchived: bool
    waveAggregatedStatus: WaveAggregatedStatusTypeDef
    creationDateTime: str
    lastModifiedDateTime: str
    tags: dict[str, str]
    ResponseMetadata: ResponseMetadataTypeDef


class WaveTypeDef(TypedDict):
    waveID: NotRequired[str]
    arn: NotRequired[str]
    name: NotRequired[str]
    description: NotRequired[str]
    isArchived: NotRequired[bool]
    waveAggregatedStatus: NotRequired[WaveAggregatedStatusTypeDef]
    creationDateTime: NotRequired[str]
    lastModifiedDateTime: NotRequired[str]
    tags: NotRequired[dict[str, str]]


class ListApplicationsResponseTypeDef(TypedDict):
    items: list[ApplicationTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListNetworkMigrationCodeGenerationsResponseTypeDef(TypedDict):
    items: list[NetworkMigrationCodeGenerationJobDetailsTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListConnectorsResponseTypeDef(TypedDict):
    items: list[ConnectorTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class DataReplicationInfoTypeDef(TypedDict):
    lagDuration: NotRequired[str]
    etaDateTime: NotRequired[str]
    replicatedDisks: NotRequired[list[DataReplicationInfoReplicatedDiskTypeDef]]
    dataReplicationState: NotRequired[DataReplicationStateType]
    dataReplicationInitiation: NotRequired[DataReplicationInitiationTypeDef]
    dataReplicationError: NotRequired[DataReplicationErrorTypeDef]
    lastSnapshotDateTime: NotRequired[str]
    replicatorId: NotRequired[str]
    stagingOutpostArn: NotRequired[str]


class ListImportFileEnrichmentsResponseTypeDef(TypedDict):
    items: list[ImportFileEnrichmentTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListExportErrorsResponseTypeDef(TypedDict):
    items: list[ExportTaskErrorTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListExportsResponseTypeDef(TypedDict):
    items: list[ExportTaskTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class StartExportResponseTypeDef(TypedDict):
    exportTask: ExportTaskTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class CreateReplicationConfigurationTemplateRequestTypeDef(TypedDict):
    stagingAreaSubnetId: str
    associateDefaultSecurityGroup: bool
    replicationServersSecurityGroupsIDs: Sequence[str]
    replicationServerInstanceType: str
    useDedicatedReplicationServer: bool
    defaultLargeStagingDiskType: ReplicationConfigurationDefaultLargeStagingDiskTypeType
    ebsEncryption: ReplicationConfigurationEbsEncryptionType
    bandwidthThrottling: int
    dataPlaneRouting: ReplicationConfigurationDataPlaneRoutingType
    createPublicIP: bool
    stagingAreaTags: Mapping[str, str]
    ebsEncryptionKeyArn: NotRequired[str]
    useFipsEndpoint: NotRequired[bool]
    tags: NotRequired[Mapping[str, str]]
    internetProtocol: NotRequired[InternetProtocolType]
    storeSnapshotOnLocalZone: NotRequired[bool]
    outpostSnapshotLocation: NotRequired[OutpostSnapshotLocationType]
    storageConfiguration: NotRequired[StorageConfigurationTypeDef]


class ReplicationConfigurationTemplateResponseTypeDef(TypedDict):
    replicationConfigurationTemplateID: str
    arn: str
    stagingAreaSubnetId: str
    associateDefaultSecurityGroup: bool
    replicationServersSecurityGroupsIDs: list[str]
    replicationServerInstanceType: str
    useDedicatedReplicationServer: bool
    defaultLargeStagingDiskType: ReplicationConfigurationDefaultLargeStagingDiskTypeType
    ebsEncryption: ReplicationConfigurationEbsEncryptionType
    ebsEncryptionKeyArn: str
    bandwidthThrottling: int
    dataPlaneRouting: ReplicationConfigurationDataPlaneRoutingType
    createPublicIP: bool
    stagingAreaTags: dict[str, str]
    useFipsEndpoint: bool
    tags: dict[str, str]
    internetProtocol: InternetProtocolType
    storeSnapshotOnLocalZone: bool
    outpostSnapshotLocation: OutpostSnapshotLocationType
    storageConfiguration: StorageConfigurationTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ReplicationConfigurationTemplateTypeDef(TypedDict):
    replicationConfigurationTemplateID: str
    arn: NotRequired[str]
    stagingAreaSubnetId: NotRequired[str]
    associateDefaultSecurityGroup: NotRequired[bool]
    replicationServersSecurityGroupsIDs: NotRequired[list[str]]
    replicationServerInstanceType: NotRequired[str]
    useDedicatedReplicationServer: NotRequired[bool]
    defaultLargeStagingDiskType: NotRequired[
        ReplicationConfigurationDefaultLargeStagingDiskTypeType
    ]
    ebsEncryption: NotRequired[ReplicationConfigurationEbsEncryptionType]
    ebsEncryptionKeyArn: NotRequired[str]
    bandwidthThrottling: NotRequired[int]
    dataPlaneRouting: NotRequired[ReplicationConfigurationDataPlaneRoutingType]
    createPublicIP: NotRequired[bool]
    stagingAreaTags: NotRequired[dict[str, str]]
    useFipsEndpoint: NotRequired[bool]
    tags: NotRequired[dict[str, str]]
    internetProtocol: NotRequired[InternetProtocolType]
    storeSnapshotOnLocalZone: NotRequired[bool]
    outpostSnapshotLocation: NotRequired[OutpostSnapshotLocationType]
    storageConfiguration: NotRequired[StorageConfigurationTypeDef]


class ReplicationConfigurationTypeDef(TypedDict):
    sourceServerID: str
    name: str
    stagingAreaSubnetId: str
    associateDefaultSecurityGroup: bool
    replicationServersSecurityGroupsIDs: list[str]
    replicationServerInstanceType: str
    useDedicatedReplicationServer: bool
    defaultLargeStagingDiskType: ReplicationConfigurationDefaultLargeStagingDiskTypeType
    replicatedDisks: list[ReplicationConfigurationReplicatedDiskTypeDef]
    ebsEncryption: ReplicationConfigurationEbsEncryptionType
    ebsEncryptionKeyArn: str
    bandwidthThrottling: int
    dataPlaneRouting: ReplicationConfigurationDataPlaneRoutingType
    createPublicIP: bool
    stagingAreaTags: dict[str, str]
    useFipsEndpoint: bool
    internetProtocol: InternetProtocolType
    storeSnapshotOnLocalZone: bool
    outpostSnapshotLocation: OutpostSnapshotLocationType
    storageConfiguration: StorageConfigurationTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateReplicationConfigurationRequestTypeDef(TypedDict):
    sourceServerID: str
    name: NotRequired[str]
    stagingAreaSubnetId: NotRequired[str]
    associateDefaultSecurityGroup: NotRequired[bool]
    replicationServersSecurityGroupsIDs: NotRequired[Sequence[str]]
    replicationServerInstanceType: NotRequired[str]
    useDedicatedReplicationServer: NotRequired[bool]
    defaultLargeStagingDiskType: NotRequired[
        ReplicationConfigurationDefaultLargeStagingDiskTypeType
    ]
    replicatedDisks: NotRequired[Sequence[ReplicationConfigurationReplicatedDiskTypeDef]]
    ebsEncryption: NotRequired[ReplicationConfigurationEbsEncryptionType]
    ebsEncryptionKeyArn: NotRequired[str]
    bandwidthThrottling: NotRequired[int]
    dataPlaneRouting: NotRequired[ReplicationConfigurationDataPlaneRoutingType]
    createPublicIP: NotRequired[bool]
    stagingAreaTags: NotRequired[Mapping[str, str]]
    useFipsEndpoint: NotRequired[bool]
    accountID: NotRequired[str]
    internetProtocol: NotRequired[InternetProtocolType]
    storeSnapshotOnLocalZone: NotRequired[bool]
    outpostSnapshotLocation: NotRequired[OutpostSnapshotLocationType]
    storageConfiguration: NotRequired[StorageConfigurationTypeDef]


class UpdateReplicationConfigurationTemplateRequestTypeDef(TypedDict):
    replicationConfigurationTemplateID: str
    arn: NotRequired[str]
    stagingAreaSubnetId: NotRequired[str]
    associateDefaultSecurityGroup: NotRequired[bool]
    replicationServersSecurityGroupsIDs: NotRequired[Sequence[str]]
    replicationServerInstanceType: NotRequired[str]
    useDedicatedReplicationServer: NotRequired[bool]
    defaultLargeStagingDiskType: NotRequired[
        ReplicationConfigurationDefaultLargeStagingDiskTypeType
    ]
    ebsEncryption: NotRequired[ReplicationConfigurationEbsEncryptionType]
    ebsEncryptionKeyArn: NotRequired[str]
    bandwidthThrottling: NotRequired[int]
    dataPlaneRouting: NotRequired[ReplicationConfigurationDataPlaneRoutingType]
    createPublicIP: NotRequired[bool]
    stagingAreaTags: NotRequired[Mapping[str, str]]
    useFipsEndpoint: NotRequired[bool]
    internetProtocol: NotRequired[InternetProtocolType]
    storeSnapshotOnLocalZone: NotRequired[bool]
    outpostSnapshotLocation: NotRequired[OutpostSnapshotLocationType]
    storageConfiguration: NotRequired[StorageConfigurationTypeDef]


class ListImportErrorsResponseTypeDef(TypedDict):
    items: list[ImportTaskErrorTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ImportTaskTypeDef(TypedDict):
    importID: NotRequired[str]
    arn: NotRequired[str]
    s3BucketSource: NotRequired[S3BucketSourceTypeDef]
    creationDateTime: NotRequired[str]
    endDateTime: NotRequired[str]
    status: NotRequired[ImportStatusType]
    progressPercentage: NotRequired[float]
    summary: NotRequired[ImportTaskSummaryTypeDef]
    tags: NotRequired[dict[str, str]]


class ListNetworkMigrationInsightsResponseTypeDef(TypedDict):
    items: list[NetworkMigrationInsightTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class DescribeJobLogItemsResponseTypeDef(TypedDict):
    items: list[JobLogTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class LifeCycleTypeDef(TypedDict):
    addedToServiceDateTime: NotRequired[str]
    firstByteDateTime: NotRequired[str]
    elapsedReplicationDuration: NotRequired[str]
    lastSeenByServiceDateTime: NotRequired[str]
    lastTest: NotRequired[LifeCycleLastTestTypeDef]
    lastCutover: NotRequired[LifeCycleLastCutoverTypeDef]
    state: NotRequired[LifeCycleStateType]


class ListNetworkMigrationAnalysisResultsResponseTypeDef(TypedDict):
    items: list[NetworkMigrationAnalysisResultTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class NetworkMigrationCodeGenerationSegmentTypeDef(TypedDict):
    jobID: NotRequired[str]
    networkMigrationExecutionID: NotRequired[str]
    networkMigrationDefinitionID: NotRequired[str]
    segmentID: NotRequired[str]
    segmentType: NotRequired[NetworkMigrationCodeGenerationSegmentTypeType]
    logicalID: NotRequired[str]
    mapperSegmentID: NotRequired[str]
    artifacts: NotRequired[list[NetworkMigrationCodeGenerationArtifactTypeDef]]
    referencedSegments: NotRequired[list[str]]
    createdAt: NotRequired[datetime]


class ListNetworkMigrationMapperSegmentsResponseTypeDef(TypedDict):
    items: list[NetworkMigrationMapperSegmentTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListNetworkMigrationDeployedStacksResponseTypeDef(TypedDict):
    items: list[NetworkMigrationDeployedStackDetailsTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListSourceServerActionsResponseTypeDef(TypedDict):
    items: list[SourceServerActionDocumentTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class JobPostLaunchActionsLaunchStatusTypeDef(TypedDict):
    ssmDocument: NotRequired[SsmDocumentOutputTypeDef]
    ssmDocumentType: NotRequired[SsmDocumentTypeType]
    executionID: NotRequired[str]
    executionStatus: NotRequired[PostLaunchActionExecutionStatusType]
    failureReason: NotRequired[str]


class PostLaunchActionsOutputTypeDef(TypedDict):
    deployment: NotRequired[PostLaunchActionsDeploymentTypeType]
    s3LogBucket: NotRequired[str]
    s3OutputKeyPrefix: NotRequired[str]
    cloudWatchLogGroupName: NotRequired[str]
    ssmDocuments: NotRequired[list[SsmDocumentOutputTypeDef]]


class PostLaunchActionsTypeDef(TypedDict):
    deployment: NotRequired[PostLaunchActionsDeploymentTypeType]
    s3LogBucket: NotRequired[str]
    s3OutputKeyPrefix: NotRequired[str]
    cloudWatchLogGroupName: NotRequired[str]
    ssmDocuments: NotRequired[Sequence[SsmDocumentTypeDef]]


class ListTemplateActionsResponseTypeDef(TypedDict):
    items: list[TemplateActionDocumentTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class OperationConfigurationUnionOutputTypeDef(TypedDict):
    securityGroup: NotRequired[SecurityGroupConfigurationOutputTypeDef]
    securityGroupRule: NotRequired[SecurityGroupRuleConfigurationTypeDef]


class SecurityGroupConfigurationTypeDef(TypedDict):
    associations: NotRequired[SecurityGroupAssociationsUnionTypeDef]


class StartNetworkMigrationMappingUpdateSegmentTypeDef(TypedDict):
    segmentID: NotRequired[str]
    segmentLogicalID: NotRequired[str]
    operation: NotRequired[SegmentOperationTypeDef]
    targetAccount: NotRequired[str]
    scopeTags: NotRequired[Mapping[str, str]]


class CreateNetworkMigrationDefinitionRequestTypeDef(TypedDict):
    name: str
    targetS3Configuration: TargetS3ConfigurationTypeDef
    targetNetwork: TargetNetworkTypeDef
    clientToken: NotRequired[str]
    description: NotRequired[str]
    sourceConfigurations: NotRequired[Sequence[SourceConfigurationTypeDef]]
    definitionType: NotRequired[DefinitionTypeType]
    targetDeployment: NotRequired[TargetDeploymentType]
    vpcProvisioningStrategy: NotRequired[VpcProvisioningStrategyType]
    cidrMappings: NotRequired[Sequence[CidrMappingTypeDef]]
    tags: NotRequired[Mapping[str, str]]
    scopeTags: NotRequired[Mapping[str, str]]


class NetworkMigrationDefinitionTypeDef(TypedDict):
    arn: str
    networkMigrationDefinitionID: str
    name: str
    description: str
    sourceConfigurations: list[SourceConfigurationTypeDef]
    definitionType: DefinitionTypeType
    targetS3Configuration: TargetS3ConfigurationTypeDef
    targetNetwork: TargetNetworkTypeDef
    targetDeployment: TargetDeploymentType
    vpcProvisioningStrategy: VpcProvisioningStrategyType
    cidrMappings: list[CidrMappingTypeDef]
    createdAt: datetime
    updatedAt: datetime
    tags: dict[str, str]
    scopeTags: dict[str, str]
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateNetworkMigrationDefinitionRequestTypeDef(TypedDict):
    networkMigrationDefinitionID: str
    name: NotRequired[str]
    description: NotRequired[str]
    sourceConfigurations: NotRequired[Sequence[SourceConfigurationTypeDef]]
    targetS3Configuration: NotRequired[TargetS3ConfigurationUpdateTypeDef]
    targetNetwork: NotRequired[TargetNetworkUpdateTypeDef]
    targetDeployment: NotRequired[TargetDeploymentType]
    vpcProvisioningStrategy: NotRequired[VpcProvisioningStrategyType]
    cidrMappings: NotRequired[Sequence[CidrMappingTypeDef]]
    scopeTags: NotRequired[Mapping[str, str]]
    definitionType: NotRequired[DefinitionTypeType]


class ListWavesResponseTypeDef(TypedDict):
    items: list[WaveTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class DescribeReplicationConfigurationTemplatesResponseTypeDef(TypedDict):
    items: list[ReplicationConfigurationTemplateTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListImportsResponseTypeDef(TypedDict):
    items: list[ImportTaskTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class StartImportResponseTypeDef(TypedDict):
    importTask: ImportTaskTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class SourceServerResponseTypeDef(TypedDict):
    sourceServerID: str
    arn: str
    isArchived: bool
    tags: dict[str, str]
    launchedInstance: LaunchedInstanceTypeDef
    dataReplicationInfo: DataReplicationInfoTypeDef
    lifeCycle: LifeCycleTypeDef
    sourceProperties: SourcePropertiesTypeDef
    replicationType: ReplicationTypeType
    vcenterClientID: str
    applicationID: str
    userProvidedID: str
    fqdnForActionFramework: str
    connectorAction: SourceServerConnectorActionTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class SourceServerTypeDef(TypedDict):
    sourceServerID: NotRequired[str]
    arn: NotRequired[str]
    isArchived: NotRequired[bool]
    tags: NotRequired[dict[str, str]]
    launchedInstance: NotRequired[LaunchedInstanceTypeDef]
    dataReplicationInfo: NotRequired[DataReplicationInfoTypeDef]
    lifeCycle: NotRequired[LifeCycleTypeDef]
    sourceProperties: NotRequired[SourcePropertiesTypeDef]
    replicationType: NotRequired[ReplicationTypeType]
    vcenterClientID: NotRequired[str]
    applicationID: NotRequired[str]
    userProvidedID: NotRequired[str]
    fqdnForActionFramework: NotRequired[str]
    connectorAction: NotRequired[SourceServerConnectorActionTypeDef]


class ListNetworkMigrationCodeGenerationSegmentsResponseTypeDef(TypedDict):
    items: list[NetworkMigrationCodeGenerationSegmentTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class PostLaunchActionsStatusTypeDef(TypedDict):
    ssmAgentDiscoveryDatetime: NotRequired[str]
    postLaunchActionsLaunchStatusList: NotRequired[list[JobPostLaunchActionsLaunchStatusTypeDef]]


class LaunchConfigurationTemplateResponseTypeDef(TypedDict):
    launchConfigurationTemplateID: str
    arn: str
    postLaunchActions: PostLaunchActionsOutputTypeDef
    enableMapAutoTagging: bool
    mapAutoTaggingMpeID: str
    mapAutoTaggingKey: str
    tags: dict[str, str]
    ec2LaunchTemplateID: str
    launchDisposition: LaunchDispositionType
    targetInstanceTypeRightSizingMethod: TargetInstanceTypeRightSizingMethodType
    copyPrivateIp: bool
    associatePublicIpAddress: bool
    copyTags: bool
    licensing: LicensingTypeDef
    bootMode: BootModeType
    smallVolumeMaxSize: int
    smallVolumeConf: LaunchTemplateDiskConfTypeDef
    largeVolumeConf: LaunchTemplateDiskConfTypeDef
    enableParametersEncryption: bool
    parametersEncryptionKey: str
    ResponseMetadata: ResponseMetadataTypeDef


class LaunchConfigurationTemplateTypeDef(TypedDict):
    launchConfigurationTemplateID: str
    arn: NotRequired[str]
    postLaunchActions: NotRequired[PostLaunchActionsOutputTypeDef]
    enableMapAutoTagging: NotRequired[bool]
    mapAutoTaggingMpeID: NotRequired[str]
    mapAutoTaggingKey: NotRequired[str]
    tags: NotRequired[dict[str, str]]
    ec2LaunchTemplateID: NotRequired[str]
    launchDisposition: NotRequired[LaunchDispositionType]
    targetInstanceTypeRightSizingMethod: NotRequired[TargetInstanceTypeRightSizingMethodType]
    copyPrivateIp: NotRequired[bool]
    associatePublicIpAddress: NotRequired[bool]
    copyTags: NotRequired[bool]
    licensing: NotRequired[LicensingTypeDef]
    bootMode: NotRequired[BootModeType]
    smallVolumeMaxSize: NotRequired[int]
    smallVolumeConf: NotRequired[LaunchTemplateDiskConfTypeDef]
    largeVolumeConf: NotRequired[LaunchTemplateDiskConfTypeDef]
    enableParametersEncryption: NotRequired[bool]
    parametersEncryptionKey: NotRequired[str]


class LaunchConfigurationTypeDef(TypedDict):
    sourceServerID: str
    name: str
    ec2LaunchTemplateID: str
    launchDisposition: LaunchDispositionType
    targetInstanceTypeRightSizingMethod: TargetInstanceTypeRightSizingMethodType
    copyPrivateIp: bool
    copyTags: bool
    licensing: LicensingTypeDef
    bootMode: BootModeType
    postLaunchActions: PostLaunchActionsOutputTypeDef
    enableMapAutoTagging: bool
    mapAutoTaggingMpeID: str
    mapAutoTaggingKey: str
    ResponseMetadata: ResponseMetadataTypeDef


PostLaunchActionsUnionTypeDef = Union[PostLaunchActionsTypeDef, PostLaunchActionsOutputTypeDef]


class NetworkMigrationMapperSegmentConstructTypeDef(TypedDict):
    constructID: NotRequired[str]
    constructType: NotRequired[str]
    name: NotRequired[str]
    description: NotRequired[str]
    logicalID: NotRequired[str]
    excluded: NotRequired[bool]
    createdAt: NotRequired[datetime]
    updatedAt: NotRequired[datetime]
    properties: NotRequired[dict[str, str]]
    enrichedProperties: NotRequired[dict[str, dict[str, Any]]]
    configuration: NotRequired[OperationConfigurationUnionOutputTypeDef]
    resourceConfiguration: NotRequired[ResourceConfigurationTypeDef]


SecurityGroupConfigurationUnionTypeDef = Union[
    SecurityGroupConfigurationTypeDef, SecurityGroupConfigurationOutputTypeDef
]


class DescribeSourceServersResponseTypeDef(TypedDict):
    items: list[SourceServerTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ParticipatingServerTypeDef(TypedDict):
    sourceServerID: str
    launchStatus: NotRequired[LaunchStatusType]
    launchedEc2InstanceID: NotRequired[str]
    postLaunchActionsStatus: NotRequired[PostLaunchActionsStatusTypeDef]


class DescribeLaunchConfigurationTemplatesResponseTypeDef(TypedDict):
    items: list[LaunchConfigurationTemplateTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class CreateLaunchConfigurationTemplateRequestTypeDef(TypedDict):
    postLaunchActions: NotRequired[PostLaunchActionsUnionTypeDef]
    enableMapAutoTagging: NotRequired[bool]
    mapAutoTaggingMpeID: NotRequired[str]
    mapAutoTaggingKey: NotRequired[str]
    tags: NotRequired[Mapping[str, str]]
    launchDisposition: NotRequired[LaunchDispositionType]
    targetInstanceTypeRightSizingMethod: NotRequired[TargetInstanceTypeRightSizingMethodType]
    copyPrivateIp: NotRequired[bool]
    associatePublicIpAddress: NotRequired[bool]
    copyTags: NotRequired[bool]
    licensing: NotRequired[LicensingTypeDef]
    bootMode: NotRequired[BootModeType]
    smallVolumeMaxSize: NotRequired[int]
    smallVolumeConf: NotRequired[LaunchTemplateDiskConfTypeDef]
    largeVolumeConf: NotRequired[LaunchTemplateDiskConfTypeDef]
    enableParametersEncryption: NotRequired[bool]
    parametersEncryptionKey: NotRequired[str]


class UpdateLaunchConfigurationRequestTypeDef(TypedDict):
    sourceServerID: str
    name: NotRequired[str]
    launchDisposition: NotRequired[LaunchDispositionType]
    targetInstanceTypeRightSizingMethod: NotRequired[TargetInstanceTypeRightSizingMethodType]
    copyPrivateIp: NotRequired[bool]
    copyTags: NotRequired[bool]
    licensing: NotRequired[LicensingTypeDef]
    bootMode: NotRequired[BootModeType]
    postLaunchActions: NotRequired[PostLaunchActionsUnionTypeDef]
    enableMapAutoTagging: NotRequired[bool]
    mapAutoTaggingMpeID: NotRequired[str]
    mapAutoTaggingKey: NotRequired[str]
    accountID: NotRequired[str]


class UpdateLaunchConfigurationTemplateRequestTypeDef(TypedDict):
    launchConfigurationTemplateID: str
    postLaunchActions: NotRequired[PostLaunchActionsUnionTypeDef]
    enableMapAutoTagging: NotRequired[bool]
    mapAutoTaggingMpeID: NotRequired[str]
    mapAutoTaggingKey: NotRequired[str]
    launchDisposition: NotRequired[LaunchDispositionType]
    targetInstanceTypeRightSizingMethod: NotRequired[TargetInstanceTypeRightSizingMethodType]
    copyPrivateIp: NotRequired[bool]
    associatePublicIpAddress: NotRequired[bool]
    copyTags: NotRequired[bool]
    licensing: NotRequired[LicensingTypeDef]
    bootMode: NotRequired[BootModeType]
    smallVolumeMaxSize: NotRequired[int]
    smallVolumeConf: NotRequired[LaunchTemplateDiskConfTypeDef]
    largeVolumeConf: NotRequired[LaunchTemplateDiskConfTypeDef]
    enableParametersEncryption: NotRequired[bool]
    parametersEncryptionKey: NotRequired[str]


class GetNetworkMigrationMapperSegmentConstructResponseTypeDef(TypedDict):
    construct: NetworkMigrationMapperSegmentConstructTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ListNetworkMigrationMapperSegmentConstructsResponseTypeDef(TypedDict):
    items: list[NetworkMigrationMapperSegmentConstructTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class OperationConfigurationUnionTypeDef(TypedDict):
    securityGroup: NotRequired[SecurityGroupConfigurationUnionTypeDef]
    securityGroupRule: NotRequired[SecurityGroupRuleConfigurationTypeDef]


JobTypeDef = TypedDict(
    "JobTypeDef",
    {
        "jobID": str,
        "arn": NotRequired[str],
        "type": NotRequired[JobTypeType],
        "initiatedBy": NotRequired[InitiatedByType],
        "creationDateTime": NotRequired[str],
        "endDateTime": NotRequired[str],
        "status": NotRequired[JobStatusType],
        "participatingServers": NotRequired[list[ParticipatingServerTypeDef]],
        "tags": NotRequired[dict[str, str]],
    },
)
OperationConfigurationUnionUnionTypeDef = Union[
    OperationConfigurationUnionTypeDef, OperationConfigurationUnionOutputTypeDef
]


class DescribeJobsResponseTypeDef(TypedDict):
    items: list[JobTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class StartCutoverResponseTypeDef(TypedDict):
    job: JobTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class StartTestResponseTypeDef(TypedDict):
    job: JobTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class TerminateTargetInstancesResponseTypeDef(TypedDict):
    job: JobTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class CreateOperationTypeDef(TypedDict):
    name: NotRequired[str]
    excluded: NotRequired[bool]
    properties: NotRequired[Mapping[str, Mapping[str, Any]]]
    configuration: NotRequired[OperationConfigurationUnionUnionTypeDef]


class UpdateOperationV2TypeDef(TypedDict):
    name: NotRequired[str]
    excluded: NotRequired[bool]
    properties: NotRequired[Mapping[str, Mapping[str, Any]]]
    propertiesToDelete: NotRequired[Sequence[str]]
    configuration: NotRequired[OperationConfigurationUnionUnionTypeDef]


class OperationUnionTypeDef(TypedDict):
    merge: NotRequired[MergeOperationTypeDef]
    split: NotRequired[SplitOperationTypeDef]
    delete: NotRequired[Mapping[str, Any]]
    update: NotRequired[UpdateOperationTypeDef]
    updateV2: NotRequired[UpdateOperationV2TypeDef]
    create: NotRequired[CreateOperationTypeDef]


class StartNetworkMigrationMappingUpdateConstructTypeDef(TypedDict):
    constructType: str
    segmentID: NotRequired[str]
    segmentLogicalID: NotRequired[str]
    constructID: NotRequired[str]
    constructLogicalID: NotRequired[str]
    operation: NotRequired[OperationUnionTypeDef]


class StartNetworkMigrationMappingUpdateRequestTypeDef(TypedDict):
    networkMigrationExecutionID: str
    networkMigrationDefinitionID: str
    constructs: NotRequired[Sequence[StartNetworkMigrationMappingUpdateConstructTypeDef]]
    segments: NotRequired[Sequence[StartNetworkMigrationMappingUpdateSegmentTypeDef]]
