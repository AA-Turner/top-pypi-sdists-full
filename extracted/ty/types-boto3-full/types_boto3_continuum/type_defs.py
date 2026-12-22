"""
Type annotations for continuum service type definitions.

[Documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/type_defs/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from types_boto3_continuum.type_defs import AffectedPackageTypeDef

    data: AffectedPackageTypeDef = ...
    ```
"""

from __future__ import annotations

import sys
from collections.abc import Mapping, Sequence
from datetime import datetime
from typing import Any, Union

from .literals import (
    ArtifactHttpMethodType,
    CodeSourceRepositoryProviderType,
    CollectorStatusType,
    DecisionReasonType,
    DeliveredChangeRequestStateType,
    DeliveryReasonType,
    DeliveryStatusType,
    DomainVerificationMethodType,
    EnforcementModeType,
    ExceptionStatusType,
    ExploitabilityVerdictType,
    ExploitEffectType,
    FindingBlockingReasonType,
    FindingDiscardReasonType,
    FindingOcsfClassType,
    FindingSeverityAdjustmentType,
    FindingSeverityIdType,
    FindingStatusType,
    FindingTypeType,
    FindingVerdictType,
    FlowVerdictValueType,
    FocusModeType,
    GitLabTargetTypeType,
    GitLabTokenRotationType,
    InspectorSeverityType,
    IntegrationTypeType,
    IssueArtifactTypeType,
    IssueEvidenceAvailabilityType,
    IssuePatchDeliveryStatusType,
    IssuePhaseType,
    IssueSeverityType,
    IssueStatusReasonType,
    IssueStatusType,
    NotPursuedReasonType,
    OperatorType,
    PackageActionType,
    PatchCreationPolicyType,
    PatchFormatType,
    PentestAuthenticationProviderTypeType,
    PentestCleanUpStrategyType,
    PentestCodeRemediationJobStatusType,
    PentestCodeRemediationStrategyType,
    PentestCodeRemediationTaskStatusType,
    PentestConfidenceLevelType,
    PentestContextTypeType,
    PentestErrorCodeType,
    PentestFindingStatusType,
    PentestFindingValidationStatusType,
    PentestJobStatusType,
    PentestJobTypeType,
    PentestNetworkTrafficRuleEffectType,
    PentestRepositoryAccessTypeType,
    PentestRiskLevelType,
    PentestRiskTypeType,
    PentestSkillTypeType,
    PentestStepNameType,
    PentestStepStatusType,
    PentestTaskExecutionStatusType,
    PentestThreatActorType,
    PentestThreatModelingStrategyType,
    PentestThreatSeverityType,
    PentestThreatStatusType,
    PolicyEnforcementModeType,
    ScanFailureStageType,
    ScanOriginType,
    ScanStatusType,
    SignalAccessLevelType,
    SignalAttackerGainsType,
    SignalBandType,
    SignalBasisType,
    SignalBlastRadiusType,
    SignalDimensionType,
    SignalStrengthType,
    SignalTargetValueType,
    SignalType,
    StrideCategoryType,
    SupplyChainPolicyTypeType,
    TargetDomainStatusType,
    ValidationConfidenceTierType,
    ValidationProofResultChangeType,
    ValidationTerminalStatusType,
    VulnerabilityAnalysisStateType,
    VulnerabilitySeverityType,
)

if sys.version_info >= (3, 12):
    from typing import Literal, NotRequired, TypedDict
else:
    from typing_extensions import Literal, NotRequired, TypedDict


__all__ = (
    "AffectedPackageTypeDef",
    "AssociateCollectorInputTypeDef",
    "AssociateCollectorOutputTypeDef",
    "AssociatedCollectorTypeDef",
    "AssociatedEnvironmentTypeDef",
    "BatchDeletePentestsInputTypeDef",
    "BatchDeletePentestsOutputTypeDef",
    "BatchGetPentestFindingsInputTypeDef",
    "BatchGetPentestFindingsOutputTypeDef",
    "BatchGetPentestJobTasksInputTypeDef",
    "BatchGetPentestJobTasksOutputTypeDef",
    "BatchGetPentestJobsInputTypeDef",
    "BatchGetPentestJobsOutputTypeDef",
    "BatchGetPentestThreatModelRunsInputTypeDef",
    "BatchGetPentestThreatModelRunsOutputTypeDef",
    "BatchGetPentestThreatsInputTypeDef",
    "BatchGetPentestThreatsOutputTypeDef",
    "BatchGetPentestsInputTypeDef",
    "BatchGetPentestsOutputTypeDef",
    "BatchGetTargetDomainsInputTypeDef",
    "BatchGetTargetDomainsOutputTypeDef",
    "CodeConfigurationDetailsTypeDef",
    "CodeScanDataTypeDef",
    "CodeScanSummaryTypeDef",
    "CodeSourceRepositoryTypeDef",
    "CollectorDetailsTypeDef",
    "CollectorSummaryTypeDef",
    "ConditionOutputTypeDef",
    "ConditionTypeDef",
    "ConditionValueOutputTypeDef",
    "ConditionValueTypeDef",
    "CreateCodeConfigurationTypeDef",
    "CreateCodeFindingInputTypeDef",
    "CreateCodeFindingOutputTypeDef",
    "CreateCodeScanInputTypeDef",
    "CreateCodeScanOutputTypeDef",
    "CreateCollectorInputTypeDef",
    "CreateCollectorOutputTypeDef",
    "CreateEnvironmentConfigurationTypeDef",
    "CreateEnvironmentInputTypeDef",
    "CreateEnvironmentOutputTypeDef",
    "CreateIntegrationInputTypeDef",
    "CreateIntegrationOutputTypeDef",
    "CreatePackageDecisionRequestTypeDef",
    "CreatePackageDecisionResponseTypeDef",
    "CreatePentestInputTypeDef",
    "CreatePentestOutputTypeDef",
    "CreateSupplyChainPolicyExceptionRequestTypeDef",
    "CreateSupplyChainPolicyExceptionResponseTypeDef",
    "CreateSupplyChainPolicyRequestTypeDef",
    "CreateSupplyChainPolicyResponseTypeDef",
    "CreateTargetDomainInputTypeDef",
    "CreateTargetDomainOutputTypeDef",
    "DecisionEvidenceTypeDef",
    "DeleteCollectorInputTypeDef",
    "DeleteEnvironmentInputTypeDef",
    "DeleteIntegrationInputTypeDef",
    "DeletePentestFailureTypeDef",
    "DeleteSupplyChainPolicyExceptionRequestTypeDef",
    "DeleteSupplyChainPolicyRequestTypeDef",
    "DeleteTargetDomainInputTypeDef",
    "DeleteTargetDomainOutputTypeDef",
    "DeliveredChangeRequestTypeDef",
    "DenyWhenOutputTypeDef",
    "DenyWhenTypeDef",
    "DestinationTargetTypeDef",
    "DisassociateCollectorInputTypeDef",
    "EmptyResponseMetadataTypeDef",
    "EnvironmentConfigurationDetailsTypeDef",
    "EnvironmentConfigurationOutputTypeDef",
    "EnvironmentConfigurationTypeDef",
    "EnvironmentConfigurationUnionTypeDef",
    "EnvironmentListEntryTypeDef",
    "EnvironmentNetworkConfigurationOutputTypeDef",
    "EnvironmentNetworkConfigurationTypeDef",
    "EnvironmentNetworkConfigurationUnionTypeDef",
    "EnvironmentRepositorySourceTypeDef",
    "EnvironmentS3IntegrationSourceTypeDef",
    "EnvironmentSourceConfigurationOutputTypeDef",
    "EnvironmentSourceConfigurationTypeDef",
    "EnvironmentSourceConfigurationUnionTypeDef",
    "FindingComplianceCheckTypeDef",
    "FindingEvidenceTypeDef",
    "FindingLocationTypeDef",
    "FindingPostureTypeDef",
    "FindingResourceTypeDef",
    "FindingSummaryTypeDef",
    "FindingValidationTypeDef",
    "FindingVulnerabilityTypeDef",
    "FlowVerdictTypeDef",
    "GetCodeFindingInputTypeDef",
    "GetCodeFindingOutputTypeDef",
    "GetCodeIssueArtifactInputTypeDef",
    "GetCodeIssueArtifactOutputTypeDef",
    "GetCodeIssueInputTypeDef",
    "GetCodeIssueOutputTypeDef",
    "GetCodeScanInputTypeDef",
    "GetCodeScanInputWaitTypeDef",
    "GetCodeScanOutputTypeDef",
    "GetCollectorDataAccessAuthorizationInputTypeDef",
    "GetCollectorInputTypeDef",
    "GetCollectorOutputTypeDef",
    "GetEnvironmentInputTypeDef",
    "GetEnvironmentOutputTypeDef",
    "GetIntegrationInputTypeDef",
    "GetIntegrationOutputTypeDef",
    "GetPackageDecisionRequestTypeDef",
    "GetPackageDecisionResponseTypeDef",
    "GetResourcePolicyInputTypeDef",
    "GetResourcePolicyOutputTypeDef",
    "GetSupplyChainManagedPolicyRequestTypeDef",
    "GetSupplyChainManagedPolicyResponseTypeDef",
    "GetSupplyChainPolicyExceptionRequestTypeDef",
    "GetSupplyChainPolicyExceptionResponseTypeDef",
    "GetSupplyChainPolicyRequestTypeDef",
    "GetSupplyChainPolicyResponseTypeDef",
    "GetVulnerabilityRequestTypeDef",
    "GetVulnerabilityResponseTypeDef",
    "GitHubAuthorizationConfigurationTypeDef",
    "GitHubConfigurationTypeDef",
    "GitHubDetailsTypeDef",
    "GitHubTargetTypeDef",
    "GitLabConfigurationTypeDef",
    "GitLabDetailsTypeDef",
    "GitLabTargetTypeDef",
    "IntegrationSummaryTypeDef",
    "IssueArtifactBodyTypeDef",
    "IssueArtifactItemTypeDef",
    "IssueArtifactProducerSummaryTypeDef",
    "IssueBudgetTypeDef",
    "IssuePatchDeliveryTypeDef",
    "IssueSummaryTypeDef",
    "KubernetesClusterRoleConfigurationTypeDef",
    "KubernetesClusterRoleUpdateTypeDef",
    "ListAssociatedCollectorsInputPaginateTypeDef",
    "ListAssociatedCollectorsInputTypeDef",
    "ListAssociatedCollectorsOutputTypeDef",
    "ListAssociatedEnvironmentsInputPaginateTypeDef",
    "ListAssociatedEnvironmentsInputTypeDef",
    "ListAssociatedEnvironmentsOutputTypeDef",
    "ListCodeFindingsInputPaginateTypeDef",
    "ListCodeFindingsInputTypeDef",
    "ListCodeFindingsOutputTypeDef",
    "ListCodeIssueArtifactsInputPaginateTypeDef",
    "ListCodeIssueArtifactsInputTypeDef",
    "ListCodeIssueArtifactsOutputTypeDef",
    "ListCodeIssuesInputPaginateTypeDef",
    "ListCodeIssuesInputTypeDef",
    "ListCodeIssuesOutputTypeDef",
    "ListCodeScansInputPaginateTypeDef",
    "ListCodeScansInputTypeDef",
    "ListCodeScansOutputTypeDef",
    "ListCollectorsOutputTypeDef",
    "ListDecisionEvidenceRequestPaginateTypeDef",
    "ListDecisionEvidenceRequestTypeDef",
    "ListDecisionEvidenceResponseTypeDef",
    "ListEnvironmentsInputPaginateTypeDef",
    "ListEnvironmentsInputTypeDef",
    "ListEnvironmentsOutputTypeDef",
    "ListIntegrationsInputPaginateTypeDef",
    "ListIntegrationsInputTypeDef",
    "ListIntegrationsOutputTypeDef",
    "ListPackageDecisionsRequestPaginateTypeDef",
    "ListPackageDecisionsRequestTypeDef",
    "ListPackageDecisionsResponseTypeDef",
    "ListPentestActorMessagesInputPaginateTypeDef",
    "ListPentestActorMessagesInputTypeDef",
    "ListPentestActorMessagesOutputTypeDef",
    "ListPentestDiscoveredEndpointsInputPaginateTypeDef",
    "ListPentestDiscoveredEndpointsInputTypeDef",
    "ListPentestDiscoveredEndpointsOutputTypeDef",
    "ListPentestFindingsInputPaginateTypeDef",
    "ListPentestFindingsInputTypeDef",
    "ListPentestFindingsOutputTypeDef",
    "ListPentestIntegratedResourcesInputPaginateTypeDef",
    "ListPentestIntegratedResourcesInputTypeDef",
    "ListPentestIntegratedResourcesOutputTypeDef",
    "ListPentestJobTasksInputPaginateTypeDef",
    "ListPentestJobTasksInputTypeDef",
    "ListPentestJobTasksOutputTypeDef",
    "ListPentestJobsInputPaginateTypeDef",
    "ListPentestJobsInputTypeDef",
    "ListPentestJobsOutputTypeDef",
    "ListPentestThreatModelRunsInputPaginateTypeDef",
    "ListPentestThreatModelRunsInputTypeDef",
    "ListPentestThreatModelRunsOutputTypeDef",
    "ListPentestThreatsInputPaginateTypeDef",
    "ListPentestThreatsInputTypeDef",
    "ListPentestThreatsOutputTypeDef",
    "ListPentestsInputPaginateTypeDef",
    "ListPentestsInputTypeDef",
    "ListPentestsOutputTypeDef",
    "ListSupplyChainPoliciesRequestPaginateTypeDef",
    "ListSupplyChainPoliciesRequestTypeDef",
    "ListSupplyChainPoliciesResponseTypeDef",
    "ListSupplyChainPolicyExceptionsRequestPaginateTypeDef",
    "ListSupplyChainPolicyExceptionsRequestTypeDef",
    "ListSupplyChainPolicyExceptionsResponseTypeDef",
    "ListTagsForResourceInputTypeDef",
    "ListTagsForResourceOutputTypeDef",
    "ListTargetDomainsInputPaginateTypeDef",
    "ListTargetDomainsInputTypeDef",
    "ListTargetDomainsOutputTypeDef",
    "ManagedPolicySummaryTypeDef",
    "MandatoryBaselineEvidenceTypeDef",
    "PackageDecisionSummaryTypeDef",
    "PackageIdentityTypeDef",
    "PaginatorConfigTypeDef",
    "PatchBodyTypeDef",
    "PatchDeliveryTypeDef",
    "PentestActorMessageTypeDef",
    "PentestActorOutputTypeDef",
    "PentestActorTypeDef",
    "PentestAssetsOutputTypeDef",
    "PentestAssetsTypeDef",
    "PentestAssetsUnionTypeDef",
    "PentestAuthenticationTypeDef",
    "PentestAwsResourcesOutputTypeDef",
    "PentestAwsResourcesTypeDef",
    "PentestAwsResourcesUnionTypeDef",
    "PentestCaCertificateSourceTypeDef",
    "PentestCategoryTypeDef",
    "PentestClientCertificateOutputTypeDef",
    "PentestClientCertificateTypeDef",
    "PentestCloudWatchLogTypeDef",
    "PentestCodeRemediationTaskDetailsTypeDef",
    "PentestCodeRemediationTaskTypeDef",
    "PentestConfigurationDetailsTypeDef",
    "PentestConfigurationInputTypeDef",
    "PentestCustomHeaderTypeDef",
    "PentestDiscoveredEndpointTypeDef",
    "PentestDocumentInfoTypeDef",
    "PentestEndpointTypeDef",
    "PentestErrorInformationTypeDef",
    "PentestExecutionContextTypeDef",
    "PentestFindingSummaryTypeDef",
    "PentestFindingTypeDef",
    "PentestGitHubRepositoryMetadataTypeDef",
    "PentestGitHubRepositoryResourceTypeDef",
    "PentestGitHubResourceCapabilitiesTypeDef",
    "PentestGitLabRepositoryMetadataTypeDef",
    "PentestGitLabRepositoryResourceTypeDef",
    "PentestGitLabResourceCapabilitiesTypeDef",
    "PentestIntegratedRepositoryTypeDef",
    "PentestIntegratedResourceInputItemTypeDef",
    "PentestIntegratedResourceMetadataTypeDef",
    "PentestIntegratedResourceSummaryTypeDef",
    "PentestIntegratedResourceTypeDef",
    "PentestJobSummaryTypeDef",
    "PentestJobTypeDef",
    "PentestLogLocationTypeDef",
    "PentestNetworkTrafficConfigOutputTypeDef",
    "PentestNetworkTrafficConfigTypeDef",
    "PentestNetworkTrafficConfigUnionTypeDef",
    "PentestNetworkTrafficRuleTypeDef",
    "PentestProviderResourceCapabilitiesTypeDef",
    "PentestSourceCodeRepositoryTypeDef",
    "PentestStepTypeDef",
    "PentestSummaryTypeDef",
    "PentestTaskSummaryTypeDef",
    "PentestTaskTypeDef",
    "PentestThreatAnchorShapeTypeDef",
    "PentestThreatEvidenceShapeTypeDef",
    "PentestThreatModelRunSummaryTypeDef",
    "PentestThreatModelRunTypeDef",
    "PentestThreatSummaryTypeDef",
    "PentestThreatTypeDef",
    "PentestTrustedCaCertificateTypeDef",
    "PentestTypeDef",
    "PentestVerificationScriptEnvVarTypeDef",
    "PentestVerificationScriptTypeDef",
    "PentestVpcConfigOutputTypeDef",
    "PentestVpcConfigTypeDef",
    "PentestVpcConfigUnionTypeDef",
    "PentestVpcOutputTypeDef",
    "PentestVpcTypeDef",
    "PentestVpcUnionTypeDef",
    "PerFindingResultTypeDef",
    "PolicyExceptionEvidenceTypeDef",
    "PolicyExceptionSummaryTypeDef",
    "PolicyListEntryTypeDef",
    "PolicyRuleMatchEvidenceTypeDef",
    "PolicySummaryTypeDef",
    "PrevalidationSignalTypeDef",
    "PrevalidationSignalsBodyTypeDef",
    "ProviderConfigurationTypeDef",
    "ProviderDetailsTypeDef",
    "PutResourcePolicyInputTypeDef",
    "PutResourcePolicyOutputTypeDef",
    "ReasoningStepTypeDef",
    "RemediationProposalBodyTypeDef",
    "ResponseMetadataTypeDef",
    "RuleOutputTypeDef",
    "RuleTypeDef",
    "S3ConfigurationTypeDef",
    "S3DetailsTypeDef",
    "S3TargetTypeDef",
    "SignalAccessPreconditionTypeDef",
    "SignalAttackerGainsDimensionTypeDef",
    "SignalBlastRadiusDimensionTypeDef",
    "SignalComputationTypeDef",
    "SignalConfidenceReasoningTypeDef",
    "SignalExploitabilityTypeDef",
    "SignalImpactDimensionsTypeDef",
    "SignalPreconditionTypeDef",
    "SignalPreconditionsTypeDef",
    "SignalTargetValueDimensionTypeDef",
    "StartIntegrationAuthorizationInputTypeDef",
    "StartIntegrationAuthorizationOutputTypeDef",
    "StartPentestCodeRemediationInputTypeDef",
    "StartPentestJobInputTypeDef",
    "StartPentestJobOutputTypeDef",
    "StartPentestThreatModelRunInputTypeDef",
    "StartPentestThreatModelRunOutputTypeDef",
    "StopPentestJobInputTypeDef",
    "StopPentestThreatModelRunInputTypeDef",
    "SupplyChainPolicyExceptionOutputTypeDef",
    "SupplyChainPolicyExceptionTypeDef",
    "SupplyChainPolicyExceptionUnionTypeDef",
    "SupplyChainPolicyOutputTypeDef",
    "SupplyChainPolicyTypeDef",
    "SupplyChainPolicyUnionTypeDef",
    "TagResourceInputTypeDef",
    "TargetDomainDnsVerificationTypeDef",
    "TargetDomainHttpVerificationTypeDef",
    "TargetDomainSummaryTypeDef",
    "TargetDomainTypeDef",
    "TargetDomainVerificationDetailsTypeDef",
    "TimestampTypeDef",
    "UntagResourceInputTypeDef",
    "UpdateCodeConfigurationTypeDef",
    "UpdateCollectorInputTypeDef",
    "UpdateCollectorOutputTypeDef",
    "UpdateEnvironmentConfigurationTypeDef",
    "UpdateEnvironmentInputTypeDef",
    "UpdateEnvironmentOutputTypeDef",
    "UpdateIntegrationInputTypeDef",
    "UpdateIntegrationOutputTypeDef",
    "UpdatePentestFindingInputTypeDef",
    "UpdatePentestInputTypeDef",
    "UpdatePentestIntegratedResourcesInputTypeDef",
    "UpdatePentestOutputTypeDef",
    "UpdateProviderConfigurationTypeDef",
    "UpdateS3ConfigurationTypeDef",
    "UpdateSupplyChainPolicyExceptionRequestTypeDef",
    "UpdateSupplyChainPolicyExceptionResponseTypeDef",
    "UpdateSupplyChainPolicyRequestTypeDef",
    "UpdateSupplyChainPolicyResponseTypeDef",
    "UpdateTargetDomainInputTypeDef",
    "UpdateTargetDomainOutputTypeDef",
    "ValidationEvidenceBodyTypeDef",
    "ValidationExecutedProofTypeDef",
    "ValidationExploitArtifactTypeDef",
    "ValidationProofCodeTypeDef",
    "ValidationProofMaterialTypeDef",
    "ValidationProofOutputTypeDef",
    "ValidationProofResultMaterialTypeDef",
    "ValidationProofSettingTypeDef",
    "ValidationSourceAnalysisTypeDef",
    "ValidationSourceReferenceTypeDef",
    "VerifyTargetDomainInputTypeDef",
    "VerifyTargetDomainOutputTypeDef",
    "WaiterConfigTypeDef",
)


class AffectedPackageTypeDef(TypedDict):
    name: str
    version: NotRequired[str]
    fixedInVersion: NotRequired[str]
    packageManager: NotRequired[str]


class AssociateCollectorInputTypeDef(TypedDict):
    environmentId: str
    collectorArn: str
    collectorDataAccessRoleArn: str
    clientToken: NotRequired[str]


class AssociatedCollectorTypeDef(TypedDict):
    collectorId: str
    collectorArn: str


class ResponseMetadataTypeDef(TypedDict):
    RequestId: str
    HTTPStatusCode: int
    HTTPHeaders: dict[str, str]
    RetryAttempts: int
    HostId: NotRequired[str]


class AssociatedEnvironmentTypeDef(TypedDict):
    environmentId: str
    environmentArn: str
    name: str
    status: Literal["ACTIVE"]
    createdAt: datetime


class BatchDeletePentestsInputTypeDef(TypedDict):
    pentestIds: Sequence[str]
    environmentId: str


class DeletePentestFailureTypeDef(TypedDict):
    pentestId: NotRequired[str]
    reason: NotRequired[str]


class BatchGetPentestFindingsInputTypeDef(TypedDict):
    environmentId: str
    findingIds: Sequence[str]


class BatchGetPentestJobTasksInputTypeDef(TypedDict):
    environmentId: str
    taskIds: Sequence[str]


class BatchGetPentestJobsInputTypeDef(TypedDict):
    pentestJobIds: Sequence[str]
    environmentId: str


class BatchGetPentestThreatModelRunsInputTypeDef(TypedDict):
    pentestThreatModelRunIds: Sequence[str]
    environmentId: str


class BatchGetPentestThreatsInputTypeDef(TypedDict):
    threatIds: Sequence[str]
    environmentId: str


class BatchGetPentestsInputTypeDef(TypedDict):
    pentestIds: Sequence[str]
    environmentId: str


class BatchGetTargetDomainsInputTypeDef(TypedDict):
    targetDomainIds: Sequence[str]


class CodeScanSummaryTypeDef(TypedDict):
    scanRunId: str
    status: ScanStatusType
    origin: ScanOriginType
    createdAt: datetime
    completedAt: NotRequired[datetime]
    failureMessage: NotRequired[str]
    failureStage: NotRequired[ScanFailureStageType]


class CollectorDetailsTypeDef(TypedDict):
    collectorDataAccessRoleArn: NotRequired[str]


class CodeScanDataTypeDef(TypedDict):
    scanRunId: str
    status: ScanStatusType
    origin: ScanOriginType
    createdAt: datetime
    completedAt: NotRequired[datetime]
    failureMessage: NotRequired[str]
    failureStage: NotRequired[ScanFailureStageType]


class CodeSourceRepositoryTypeDef(TypedDict):
    integrationId: str
    provider: CodeSourceRepositoryProviderType
    repository: str
    workspaceName: str
    commitSha: NotRequired[str]
    branch: NotRequired[str]


CollectorSummaryTypeDef = TypedDict(
    "CollectorSummaryTypeDef",
    {
        "collectorId": str,
        "collectorArn": str,
        "type": Literal["AWS_COLLECTOR"],
        "status": CollectorStatusType,
        "createdAt": datetime,
    },
)


class PackageIdentityTypeDef(TypedDict):
    ecosystem: str
    name: str
    version: NotRequired[str]
    versionRange: NotRequired[str]


class CreateCodeFindingInputTypeDef(TypedDict):
    environmentId: str
    ocsfDocument: Mapping[str, Any]
    clientToken: NotRequired[str]


class CreateCodeScanInputTypeDef(TypedDict):
    environmentId: str
    clientToken: NotRequired[str]


class KubernetesClusterRoleConfigurationTypeDef(TypedDict):
    roleArn: str
    externalId: NotRequired[str]


class CreatePackageDecisionRequestTypeDef(TypedDict):
    purl: str
    clientToken: NotRequired[str]


class PentestCloudWatchLogTypeDef(TypedDict):
    logGroup: NotRequired[str]
    logStream: NotRequired[str]


class CreateTargetDomainInputTypeDef(TypedDict):
    targetDomainName: str
    verificationMethod: DomainVerificationMethodType
    tags: NotRequired[Mapping[str, str]]


class MandatoryBaselineEvidenceTypeDef(TypedDict):
    baselineArn: str
    vulnerabilityIds: NotRequired[list[str]]


class PolicyExceptionEvidenceTypeDef(TypedDict):
    exceptionArn: str
    policyArn: str
    ruleIds: list[str]


class PolicyRuleMatchEvidenceTypeDef(TypedDict):
    policyArn: str
    ruleId: str
    enforcementMode: EnforcementModeType


class DeleteCollectorInputTypeDef(TypedDict):
    collectorId: str


class DeleteEnvironmentInputTypeDef(TypedDict):
    environmentId: str


class DeleteIntegrationInputTypeDef(TypedDict):
    integrationId: str


DeleteSupplyChainPolicyExceptionRequestTypeDef = TypedDict(
    "DeleteSupplyChainPolicyExceptionRequestTypeDef",
    {
        "id": str,
    },
)
DeleteSupplyChainPolicyRequestTypeDef = TypedDict(
    "DeleteSupplyChainPolicyRequestTypeDef",
    {
        "id": str,
    },
)


class DeleteTargetDomainInputTypeDef(TypedDict):
    targetDomainId: str


class DeliveredChangeRequestTypeDef(TypedDict):
    state: DeliveredChangeRequestStateType
    checkedAt: datetime
    mergedAt: NotRequired[datetime]
    closedAt: NotRequired[datetime]


class GitHubTargetTypeDef(TypedDict):
    owner: str
    repository: str
    pullRequestNumber: NotRequired[int]
    headSha: NotRequired[str]


class GitLabTargetTypeDef(TypedDict):
    projectPath: str
    mergeRequestNumber: NotRequired[int]
    mergeRequestUri: NotRequired[str]
    headSha: NotRequired[str]


class S3TargetTypeDef(TypedDict):
    bucket: str
    key: str
    version: NotRequired[str]


class DisassociateCollectorInputTypeDef(TypedDict):
    environmentId: str
    collectorArn: str


class EnvironmentNetworkConfigurationOutputTypeDef(TypedDict):
    allowedDomains: NotRequired[list[str]]


class IssueBudgetTypeDef(TypedDict):
    maxIssuesPerScan: int


class EnvironmentListEntryTypeDef(TypedDict):
    environmentId: str
    environmentArn: str
    name: str
    status: Literal["ACTIVE"]
    createdAt: datetime


class EnvironmentNetworkConfigurationTypeDef(TypedDict):
    allowedDomains: NotRequired[Sequence[str]]


class EnvironmentRepositorySourceTypeDef(TypedDict):
    integrationId: str
    repository: str
    defaultBranch: NotRequired[str]


class EnvironmentS3IntegrationSourceTypeDef(TypedDict):
    integrationId: str
    codePrefix: NotRequired[str]
    contextPrefix: NotRequired[str]


class FindingComplianceCheckTypeDef(TypedDict):
    uid: NotRequired[str]
    name: NotRequired[str]
    description: NotRequired[str]


class FindingEvidenceTypeDef(TypedDict):
    file: NotRequired[str]
    line: NotRequired[int]
    snippet: NotRequired[str]


class FindingLocationTypeDef(TypedDict):
    filePath: NotRequired[str]
    startLine: NotRequired[int]
    endLine: NotRequired[int]


FindingResourceTypeDef = TypedDict(
    "FindingResourceTypeDef",
    {
        "uid": NotRequired[str],
        "name": NotRequired[str],
        "type": NotRequired[str],
        "region": NotRequired[str],
    },
)


class FlowVerdictTypeDef(TypedDict):
    flowId: str
    verdict: FlowVerdictValueType
    confidence: NotRequired[float]
    evidence: NotRequired[list[str]]


class GetCodeFindingInputTypeDef(TypedDict):
    environmentId: str
    findingId: str


class GetCodeIssueArtifactInputTypeDef(TypedDict):
    environmentId: str
    issueId: str
    artifactId: str


class IssueArtifactProducerSummaryTypeDef(TypedDict):
    agent: str


class GetCodeIssueInputTypeDef(TypedDict):
    environmentId: str
    issueId: str


class IssuePatchDeliveryTypeDef(TypedDict):
    status: IssuePatchDeliveryStatusType
    patchCount: int
    succeededCount: int
    failedCount: int
    failureReasons: NotRequired[list[DeliveryReasonType]]
    skippedReasons: NotRequired[list[DeliveryReasonType]]


class GetCodeScanInputTypeDef(TypedDict):
    environmentId: str
    scanRunId: str


class WaiterConfigTypeDef(TypedDict):
    Delay: NotRequired[int]
    MaxAttempts: NotRequired[int]


class GetCollectorDataAccessAuthorizationInputTypeDef(TypedDict):
    accountId: str
    collectorId: str
    environmentArn: NotRequired[str]


class GetCollectorInputTypeDef(TypedDict):
    collectorId: str


class GetEnvironmentInputTypeDef(TypedDict):
    environmentId: str


class GetIntegrationInputTypeDef(TypedDict):
    integrationId: str


class GetPackageDecisionRequestTypeDef(TypedDict):
    decisionId: str


class GetResourcePolicyInputTypeDef(TypedDict):
    arn: str


GetSupplyChainManagedPolicyRequestTypeDef = TypedDict(
    "GetSupplyChainManagedPolicyRequestTypeDef",
    {
        "id": str,
    },
)
GetSupplyChainPolicyExceptionRequestTypeDef = TypedDict(
    "GetSupplyChainPolicyExceptionRequestTypeDef",
    {
        "id": str,
    },
)
GetSupplyChainPolicyRequestTypeDef = TypedDict(
    "GetSupplyChainPolicyRequestTypeDef",
    {
        "id": str,
    },
)


class GetVulnerabilityRequestTypeDef(TypedDict):
    vulnerabilityId: str


class GitHubAuthorizationConfigurationTypeDef(TypedDict):
    authorizationCode: str
    state: str
    redirectUrl: NotRequired[str]


class GitHubDetailsTypeDef(TypedDict):
    organizationName: NotRequired[str]


class GitLabConfigurationTypeDef(TypedDict):
    instanceUrl: str
    targetType: GitLabTargetTypeType
    targetPath: str
    accessToken: str


class GitLabDetailsTypeDef(TypedDict):
    instanceUrl: str
    targetType: GitLabTargetTypeType
    targetPath: str
    tokenRotation: GitLabTokenRotationType
    expiresAt: NotRequired[datetime]


RemediationProposalBodyTypeDef = TypedDict(
    "RemediationProposalBodyTypeDef",
    {
        "patch": str,
        "format": NotRequired[PatchFormatType],
        "filename": NotRequired[str],
        "patchSha256": NotRequired[str],
    },
)


class PaginatorConfigTypeDef(TypedDict):
    MaxItems: NotRequired[int]
    PageSize: NotRequired[int]
    StartingToken: NotRequired[str]


class ListAssociatedCollectorsInputTypeDef(TypedDict):
    environmentId: str
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListAssociatedEnvironmentsInputTypeDef(TypedDict):
    collectorId: str
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListCodeFindingsInputTypeDef(TypedDict):
    environmentId: str
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListCodeIssueArtifactsInputTypeDef(TypedDict):
    environmentId: str
    issueId: str
    artifactType: NotRequired[IssueArtifactTypeType]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListCodeIssuesInputTypeDef(TypedDict):
    environmentId: str
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListCodeScansInputTypeDef(TypedDict):
    environmentId: str
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListDecisionEvidenceRequestTypeDef(TypedDict):
    decisionId: str
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListEnvironmentsInputTypeDef(TypedDict):
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListIntegrationsInputTypeDef(TypedDict):
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


TimestampTypeDef = Union[datetime, str]


class PackageDecisionSummaryTypeDef(TypedDict):
    decisionId: str
    evaluatedAt: datetime
    completedAt: datetime
    canonicalPurl: str
    evaluatedAction: PackageActionType
    enforcementAction: PackageActionType
    enforcementMode: EnforcementModeType
    reason: DecisionReasonType


class ListPentestActorMessagesInputTypeDef(TypedDict):
    environmentId: str
    pentestId: str
    actorIdentifier: str
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class PentestActorMessageTypeDef(TypedDict):
    sender: NotRequired[str]
    subject: NotRequired[str]
    body: NotRequired[str]
    receivedAt: NotRequired[datetime]


class ListPentestDiscoveredEndpointsInputTypeDef(TypedDict):
    pentestJobId: str
    environmentId: str
    maxResults: NotRequired[int]
    prefix: NotRequired[str]
    nextToken: NotRequired[str]


class PentestDiscoveredEndpointTypeDef(TypedDict):
    uri: str
    pentestJobId: str
    taskId: str
    environmentId: str
    evidence: NotRequired[str]
    operation: NotRequired[str]
    description: NotRequired[str]


class ListPentestFindingsInputTypeDef(TypedDict):
    environmentId: str
    maxResults: NotRequired[int]
    pentestJobId: NotRequired[str]
    nextToken: NotRequired[str]
    riskLevel: NotRequired[PentestRiskLevelType]
    status: NotRequired[PentestFindingStatusType]
    confidence: NotRequired[PentestConfidenceLevelType]
    name: NotRequired[str]
    riskType: NotRequired[str]


class PentestFindingSummaryTypeDef(TypedDict):
    findingId: str
    environmentId: str
    pentestId: NotRequired[str]
    pentestJobId: NotRequired[str]
    name: NotRequired[str]
    status: NotRequired[PentestFindingStatusType]
    riskType: NotRequired[str]
    riskLevel: NotRequired[PentestRiskLevelType]
    confidence: NotRequired[PentestConfidenceLevelType]
    createdAt: NotRequired[datetime]
    updatedAt: NotRequired[datetime]
    validationStatus: NotRequired[PentestFindingValidationStatusType]


class ListPentestIntegratedResourcesInputTypeDef(TypedDict):
    environmentId: str
    integrationId: NotRequired[str]
    resourceType: NotRequired[Literal["CODE_REPOSITORY"]]
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]


class ListPentestJobTasksInputTypeDef(TypedDict):
    environmentId: str
    pentestJobId: str
    maxResults: NotRequired[int]
    stepName: NotRequired[PentestStepNameType]
    categoryName: NotRequired[str]
    nextToken: NotRequired[str]


class PentestTaskSummaryTypeDef(TypedDict):
    taskId: str
    pentestId: NotRequired[str]
    pentestJobId: NotRequired[str]
    environmentId: NotRequired[str]
    title: NotRequired[str]
    riskType: NotRequired[PentestRiskTypeType]
    executionStatus: NotRequired[PentestTaskExecutionStatusType]
    createdAt: NotRequired[datetime]
    updatedAt: NotRequired[datetime]
    taskHours: NotRequired[float]


class ListPentestJobsInputTypeDef(TypedDict):
    pentestId: str
    environmentId: str
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]
    jobType: NotRequired[PentestJobTypeType]


class PentestJobSummaryTypeDef(TypedDict):
    pentestJobId: str
    pentestId: str
    title: NotRequired[str]
    status: NotRequired[PentestJobStatusType]
    createdAt: NotRequired[datetime]
    updatedAt: NotRequired[datetime]
    jobType: NotRequired[PentestJobTypeType]


class ListPentestThreatModelRunsInputTypeDef(TypedDict):
    pentestId: str
    environmentId: str
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class PentestThreatModelRunSummaryTypeDef(TypedDict):
    pentestThreatModelRunId: str
    pentestId: str
    environmentId: NotRequired[str]
    title: NotRequired[str]
    status: NotRequired[PentestJobStatusType]
    createdAt: NotRequired[datetime]
    updatedAt: NotRequired[datetime]


class ListPentestThreatsInputTypeDef(TypedDict):
    pentestThreatModelRunId: str
    environmentId: str
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]


class PentestThreatSummaryTypeDef(TypedDict):
    threatId: NotRequired[str]
    pentestThreatModelRunId: NotRequired[str]
    title: NotRequired[str]
    statement: NotRequired[str]
    severity: NotRequired[PentestThreatSeverityType]
    status: NotRequired[PentestThreatStatusType]
    stride: NotRequired[list[StrideCategoryType]]
    createdBy: NotRequired[PentestThreatActorType]
    createdAt: NotRequired[datetime]
    updatedAt: NotRequired[datetime]


class ListPentestsInputTypeDef(TypedDict):
    environmentId: str
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class PentestSummaryTypeDef(TypedDict):
    pentestId: str
    environmentId: str
    title: str
    createdAt: NotRequired[datetime]
    updatedAt: NotRequired[datetime]


class ListSupplyChainPoliciesRequestTypeDef(TypedDict):
    policyType: NotRequired[SupplyChainPolicyTypeType]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListSupplyChainPolicyExceptionsRequestTypeDef(TypedDict):
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


PolicyExceptionSummaryTypeDef = TypedDict(
    "PolicyExceptionSummaryTypeDef",
    {
        "id": str,
        "arn": str,
        "name": str,
        "policyArn": str,
        "ruleIds": list[str],
        "status": ExceptionStatusType,
        "expiresAt": datetime,
        "createdAt": datetime,
        "updatedAt": datetime,
    },
)


class ListTagsForResourceInputTypeDef(TypedDict):
    resourceArn: str


class ListTargetDomainsInputTypeDef(TypedDict):
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]


class TargetDomainSummaryTypeDef(TypedDict):
    targetDomainId: str
    domainName: str
    verificationStatus: NotRequired[TargetDomainStatusType]


ManagedPolicySummaryTypeDef = TypedDict(
    "ManagedPolicySummaryTypeDef",
    {
        "id": str,
        "policyType": SupplyChainPolicyTypeType,
        "arn": str,
        "managedBy": str,
        "name": str,
    },
)


class PentestAuthenticationTypeDef(TypedDict):
    providerType: NotRequired[PentestAuthenticationProviderTypeType]
    value: NotRequired[str]


class PentestClientCertificateOutputTypeDef(TypedDict):
    name: str
    secretArn: str
    origins: list[str]


class PentestDocumentInfoTypeDef(TypedDict):
    s3Location: NotRequired[str]


class PentestEndpointTypeDef(TypedDict):
    uri: NotRequired[str]


class PentestIntegratedRepositoryTypeDef(TypedDict):
    integrationId: str
    providerResourceId: str
    branch: NotRequired[str]


class PentestSourceCodeRepositoryTypeDef(TypedDict):
    s3Location: NotRequired[str]


class PentestClientCertificateTypeDef(TypedDict):
    name: str
    secretArn: str
    origins: Sequence[str]


class PentestVpcOutputTypeDef(TypedDict):
    vpcArn: str
    securityGroupArns: list[str]
    subnetArns: list[str]


class PentestCaCertificateSourceTypeDef(TypedDict):
    inlinePem: NotRequired[str]
    s3Location: NotRequired[str]


class PentestCategoryTypeDef(TypedDict):
    name: NotRequired[str]
    isPrimary: NotRequired[bool]


class PentestCodeRemediationTaskDetailsTypeDef(TypedDict):
    repoName: NotRequired[str]
    codeDiffLink: NotRequired[str]
    pullRequestLink: NotRequired[str]
    status: NotRequired[PentestCodeRemediationJobStatusType]
    statusCode: NotRequired[str]
    statusReason: NotRequired[str]


class PentestCustomHeaderTypeDef(TypedDict):
    name: NotRequired[str]
    value: NotRequired[str]


class PentestErrorInformationTypeDef(TypedDict):
    code: NotRequired[PentestErrorCodeType]
    message: NotRequired[str]


class PentestExecutionContextTypeDef(TypedDict):
    contextType: NotRequired[PentestContextTypeType]
    context: NotRequired[str]
    timestamp: NotRequired[datetime]


class PentestGitHubRepositoryMetadataTypeDef(TypedDict):
    name: str
    providerResourceId: str
    owner: str
    reference: NotRequired[str]
    instanceUrl: NotRequired[str]
    accessType: NotRequired[PentestRepositoryAccessTypeType]


class PentestGitHubRepositoryResourceTypeDef(TypedDict):
    name: str
    owner: str
    providerResourceId: NotRequired[str]


class PentestGitHubResourceCapabilitiesTypeDef(TypedDict):
    remediateCode: NotRequired[bool]


class PentestGitLabRepositoryMetadataTypeDef(TypedDict):
    name: str
    providerResourceId: str
    namespace: str
    reference: NotRequired[str]
    instanceUrl: NotRequired[str]
    accessType: NotRequired[PentestRepositoryAccessTypeType]


class PentestGitLabRepositoryResourceTypeDef(TypedDict):
    name: str
    namespace: str
    providerResourceId: NotRequired[str]


class PentestGitLabResourceCapabilitiesTypeDef(TypedDict):
    remediateCode: NotRequired[bool]


class PentestStepTypeDef(TypedDict):
    name: NotRequired[PentestStepNameType]
    status: NotRequired[PentestStepStatusType]
    createdAt: NotRequired[datetime]
    updatedAt: NotRequired[datetime]


class PentestVpcConfigOutputTypeDef(TypedDict):
    vpcArn: NotRequired[str]
    securityGroupArns: NotRequired[list[str]]
    subnetArns: NotRequired[list[str]]


class PentestNetworkTrafficRuleTypeDef(TypedDict):
    effect: NotRequired[PentestNetworkTrafficRuleEffectType]
    pattern: NotRequired[str]
    networkTrafficRuleType: NotRequired[Literal["URL"]]


PentestThreatAnchorShapeTypeDef = TypedDict(
    "PentestThreatAnchorShapeTypeDef",
    {
        "kind": NotRequired[str],
        "id": NotRequired[str],
    },
)


class PentestThreatEvidenceShapeTypeDef(TypedDict):
    packageId: NotRequired[str]
    path: NotRequired[str]


class PentestVerificationScriptEnvVarTypeDef(TypedDict):
    name: NotRequired[str]
    value: NotRequired[str]


class PentestVpcConfigTypeDef(TypedDict):
    vpcArn: NotRequired[str]
    securityGroupArns: NotRequired[Sequence[str]]
    subnetArns: NotRequired[Sequence[str]]


class PentestVpcTypeDef(TypedDict):
    vpcArn: str
    securityGroupArns: Sequence[str]
    subnetArns: Sequence[str]


class ReasoningStepTypeDef(TypedDict):
    step: int
    claim: str
    source: str
    confidence: NotRequired[float]


class ValidationExploitArtifactTypeDef(TypedDict):
    payload: str
    targetUrl: str
    httpMethod: ArtifactHttpMethodType
    effect: ExploitEffectType
    headers: NotRequired[dict[str, str]]
    responseStatus: NotRequired[int]
    responseSnippet: NotRequired[str]


PolicySummaryTypeDef = TypedDict(
    "PolicySummaryTypeDef",
    {
        "id": str,
        "policyType": SupplyChainPolicyTypeType,
        "arn": str,
        "name": str,
        "createdAt": datetime,
        "updatedAt": datetime,
    },
)


class SignalComputationTypeDef(TypedDict):
    likelihoodBand: NotRequired[SignalBandType]
    impactBand: NotRequired[SignalBandType]
    barriers: NotRequired[int]


class SignalConfidenceReasoningTypeDef(TypedDict):
    summary: str
    factors: NotRequired[list[str]]


class SignalExploitabilityTypeDef(TypedDict):
    verdict: NotRequired[ExploitabilityVerdictType]
    reachedCrownJewels: NotRequired[bool]
    highestLayerReached: NotRequired[int]
    confidenceTier: NotRequired[ValidationConfidenceTierType]
    scriptable: NotRequired[bool]
    sourceValidationArtifactId: NotRequired[str]


class S3ConfigurationTypeDef(TypedDict):
    bucket: str
    roleArn: str
    externalId: str


class S3DetailsTypeDef(TypedDict):
    bucket: str
    roleArn: str


class PutResourcePolicyInputTypeDef(TypedDict):
    arn: str
    policy: NotRequired[str]
    expectedRevisionId: NotRequired[str]


class SignalAccessPreconditionTypeDef(TypedDict):
    value: NotRequired[SignalAccessLevelType]
    basis: NotRequired[SignalBasisType]
    reason: NotRequired[str]
    missingInfo: NotRequired[str]


class SignalAttackerGainsDimensionTypeDef(TypedDict):
    value: NotRequired[SignalAttackerGainsType]
    basis: NotRequired[SignalBasisType]
    reason: NotRequired[str]
    missingInfo: NotRequired[str]


class SignalBlastRadiusDimensionTypeDef(TypedDict):
    value: NotRequired[SignalBlastRadiusType]
    basis: NotRequired[SignalBasisType]
    reason: NotRequired[str]
    missingInfo: NotRequired[str]


class SignalTargetValueDimensionTypeDef(TypedDict):
    value: NotRequired[SignalTargetValueType]
    basis: NotRequired[SignalBasisType]
    reason: NotRequired[str]
    missingInfo: NotRequired[str]


class SignalPreconditionTypeDef(TypedDict):
    value: NotRequired[bool]
    basis: NotRequired[SignalBasisType]
    reason: NotRequired[str]
    missingInfo: NotRequired[str]


class StartIntegrationAuthorizationInputTypeDef(TypedDict):
    providerType: Literal["GITHUB"]
    name: NotRequired[str]


class StartPentestCodeRemediationInputTypeDef(TypedDict):
    environmentId: str
    pentestJobId: str
    findingIds: Sequence[str]


class StartPentestJobInputTypeDef(TypedDict):
    environmentId: str
    pentestId: str
    jobType: NotRequired[PentestJobTypeType]
    selectedFindingIds: NotRequired[Sequence[str]]


class StartPentestThreatModelRunInputTypeDef(TypedDict):
    environmentId: str
    pentestId: str


class StopPentestJobInputTypeDef(TypedDict):
    environmentId: str
    pentestJobId: str


class StopPentestThreatModelRunInputTypeDef(TypedDict):
    environmentId: str
    pentestThreatModelRunId: str


class TagResourceInputTypeDef(TypedDict):
    resourceArn: str
    tags: Mapping[str, str]


class TargetDomainDnsVerificationTypeDef(TypedDict):
    token: NotRequired[str]
    dnsRecordName: NotRequired[str]
    dnsRecordType: NotRequired[Literal["TXT"]]


class TargetDomainHttpVerificationTypeDef(TypedDict):
    token: NotRequired[str]
    routePath: NotRequired[str]


class UntagResourceInputTypeDef(TypedDict):
    resourceArn: str
    tagKeys: Sequence[str]


class UpdatePentestFindingInputTypeDef(TypedDict):
    findingId: str
    environmentId: str
    riskLevel: NotRequired[PentestRiskLevelType]
    status: NotRequired[PentestFindingStatusType]
    customerNote: NotRequired[str]
    name: NotRequired[str]
    description: NotRequired[str]
    riskType: NotRequired[str]
    riskScore: NotRequired[str]
    attackScript: NotRequired[str]
    reasoning: NotRequired[str]


class UpdateS3ConfigurationTypeDef(TypedDict):
    roleArn: str
    externalId: NotRequired[str]


class UpdateTargetDomainInputTypeDef(TypedDict):
    targetDomainId: str
    verificationMethod: DomainVerificationMethodType


class ValidationProofOutputTypeDef(TypedDict):
    consoleOutput: str


class ValidationProofResultMaterialTypeDef(TypedDict):
    path: str
    change: ValidationProofResultChangeType
    before: NotRequired[str]
    after: NotRequired[str]


class ValidationProofSettingTypeDef(TypedDict):
    testBoundary: str
    conditions: list[str]
    substitutions: list[str]


class ValidationProofMaterialTypeDef(TypedDict):
    content: str
    path: NotRequired[str]


class ValidationSourceReferenceTypeDef(TypedDict):
    nodeId: str
    path: str
    startLine: int
    excerpt: str
    endLine: NotRequired[int]


class VerifyTargetDomainInputTypeDef(TypedDict):
    targetDomainId: str


class AssociateCollectorOutputTypeDef(TypedDict):
    environmentId: str
    environmentArn: str
    associatedCollector: AssociatedCollectorTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class CreateCodeFindingOutputTypeDef(TypedDict):
    findingId: str
    findingArn: str
    title: str
    status: FindingStatusType
    createdAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


CreateCollectorOutputTypeDef = TypedDict(
    "CreateCollectorOutputTypeDef",
    {
        "collectorId": str,
        "collectorArn": str,
        "type": Literal["AWS_COLLECTOR"],
        "status": CollectorStatusType,
        "createdAt": datetime,
        "tags": dict[str, str],
        "ResponseMetadata": ResponseMetadataTypeDef,
    },
)


class CreateEnvironmentOutputTypeDef(TypedDict):
    environmentId: str
    environmentArn: str
    status: Literal["ACTIVE"]
    createdAt: datetime
    tags: dict[str, str]
    ResponseMetadata: ResponseMetadataTypeDef


class CreateIntegrationOutputTypeDef(TypedDict):
    integrationId: str
    integrationArn: str
    createdAt: datetime
    kmsKeyId: str
    tags: dict[str, str]
    ResponseMetadata: ResponseMetadataTypeDef


class CreatePackageDecisionResponseTypeDef(TypedDict):
    decisionId: str
    canonicalPurl: str
    evaluatedAction: PackageActionType
    enforcementAction: PackageActionType
    enforcementMode: EnforcementModeType
    reason: DecisionReasonType
    ResponseMetadata: ResponseMetadataTypeDef


class DeleteTargetDomainOutputTypeDef(TypedDict):
    targetDomainId: str
    ResponseMetadata: ResponseMetadataTypeDef


class EmptyResponseMetadataTypeDef(TypedDict):
    ResponseMetadata: ResponseMetadataTypeDef


GetCollectorOutputTypeDef = TypedDict(
    "GetCollectorOutputTypeDef",
    {
        "collectorId": str,
        "collectorArn": str,
        "type": Literal["AWS_COLLECTOR"],
        "status": CollectorStatusType,
        "configRecorderArn": str,
        "kubernetesClusterRoleArn": str,
        "createdAt": datetime,
        "updatedAt": datetime,
        "tags": dict[str, str],
        "ResponseMetadata": ResponseMetadataTypeDef,
    },
)


class GetPackageDecisionResponseTypeDef(TypedDict):
    decisionId: str
    evaluatedAt: datetime
    completedAt: datetime
    canonicalPurl: str
    evaluatedAction: PackageActionType
    enforcementAction: PackageActionType
    enforcementMode: EnforcementModeType
    reason: DecisionReasonType
    ResponseMetadata: ResponseMetadataTypeDef


class GetResourcePolicyOutputTypeDef(TypedDict):
    arn: str
    policy: str
    revisionId: str
    ResponseMetadata: ResponseMetadataTypeDef


GetVulnerabilityResponseTypeDef = TypedDict(
    "GetVulnerabilityResponseTypeDef",
    {
        "id": str,
        "malicious": bool,
        "severity": VulnerabilitySeverityType,
        "analysisState": VulnerabilityAnalysisStateType,
        "description": str,
        "cwes": list[int],
        "advisoryUrls": list[str],
        "ResponseMetadata": ResponseMetadataTypeDef,
    },
)


class ListAssociatedCollectorsOutputTypeDef(TypedDict):
    associatedCollectors: list[AssociatedCollectorTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListTagsForResourceOutputTypeDef(TypedDict):
    tags: dict[str, str]
    ResponseMetadata: ResponseMetadataTypeDef


class PutResourcePolicyOutputTypeDef(TypedDict):
    arn: str
    policy: str
    revisionId: str
    ResponseMetadata: ResponseMetadataTypeDef


class StartIntegrationAuthorizationOutputTypeDef(TypedDict):
    state: str
    codeChallenge: str
    codeChallengeMethod: Literal["S256"]
    expiresAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class StartPentestJobOutputTypeDef(TypedDict):
    title: str
    status: PentestJobStatusType
    createdAt: datetime
    updatedAt: datetime
    pentestId: str
    pentestJobId: str
    environmentId: str
    ResponseMetadata: ResponseMetadataTypeDef


class StartPentestThreatModelRunOutputTypeDef(TypedDict):
    pentestThreatModelRunId: str
    pentestId: str
    environmentId: str
    title: str
    status: PentestJobStatusType
    createdAt: datetime
    updatedAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


UpdateCollectorOutputTypeDef = TypedDict(
    "UpdateCollectorOutputTypeDef",
    {
        "collectorId": str,
        "collectorArn": str,
        "type": Literal["AWS_COLLECTOR"],
        "status": CollectorStatusType,
        "configRecorderArn": str,
        "kubernetesClusterRoleArn": str,
        "createdAt": datetime,
        "updatedAt": datetime,
        "ResponseMetadata": ResponseMetadataTypeDef,
    },
)


class VerifyTargetDomainOutputTypeDef(TypedDict):
    targetDomainId: str
    domainName: str
    createdAt: datetime
    updatedAt: datetime
    verifiedAt: datetime
    status: TargetDomainStatusType
    verificationStatusReason: str
    ResponseMetadata: ResponseMetadataTypeDef


class ListAssociatedEnvironmentsOutputTypeDef(TypedDict):
    associatedEnvironments: list[AssociatedEnvironmentTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class CreateCodeScanOutputTypeDef(TypedDict):
    scan: CodeScanSummaryTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ListCodeScansOutputTypeDef(TypedDict):
    scans: list[CodeScanSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class GetCodeScanOutputTypeDef(TypedDict):
    scan: CodeScanDataTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


FindingSummaryTypeDef = TypedDict(
    "FindingSummaryTypeDef",
    {
        "findingId": str,
        "findingArn": str,
        "environmentId": str,
        "source": str,
        "sourceFindingId": str,
        "reportedAt": datetime,
        "status": FindingStatusType,
        "statusUpdatedAt": datetime,
        "createdAt": datetime,
        "type": FindingTypeType,
        "title": str,
        "severity": FindingSeverityIdType,
        "scanRunId": NotRequired[str],
        "statusMessage": NotRequired[str],
        "discardReason": NotRequired[FindingDiscardReasonType],
        "discardReasoning": NotRequired[str],
        "duplicateOfIssueId": NotRequired[str],
        "createdIssueId": NotRequired[str],
        "completedAt": NotRequired[datetime],
        "sourceRepository": NotRequired[CodeSourceRepositoryTypeDef],
        "category": NotRequired[str],
        "filePath": NotRequired[str],
        "notPursuedReason": NotRequired[NotPursuedReasonType],
    },
)


class IssueSummaryTypeDef(TypedDict):
    issueId: str
    issueArn: str
    name: str
    status: IssueStatusType
    statusUpdatedAt: datetime
    createdAt: datetime
    sourceRepository: NotRequired[CodeSourceRepositoryTypeDef]
    severity: NotRequired[IssueSeverityType]
    confidence: NotRequired[int]
    phase: NotRequired[IssuePhaseType]
    statusReason: NotRequired[IssueStatusReasonType]
    statusMessage: NotRequired[str]
    updatedAt: NotRequired[datetime]


class ListCollectorsOutputTypeDef(TypedDict):
    items: list[CollectorSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class ConditionValueOutputTypeDef(TypedDict):
    packageIdentity: NotRequired[PackageIdentityTypeDef]
    severity: NotRequired[InspectorSeverityType]
    stringValue: NotRequired[str]
    stringSet: NotRequired[list[str]]


class ConditionValueTypeDef(TypedDict):
    packageIdentity: NotRequired[PackageIdentityTypeDef]
    severity: NotRequired[InspectorSeverityType]
    stringValue: NotRequired[str]
    stringSet: NotRequired[Sequence[str]]


class SupplyChainPolicyExceptionOutputTypeDef(TypedDict):
    name: str
    policyArn: str
    ruleIds: list[str]
    package: PackageIdentityTypeDef
    justification: str
    expiresAt: datetime


CreateCollectorInputTypeDef = TypedDict(
    "CreateCollectorInputTypeDef",
    {
        "type": NotRequired[Literal["AWS_COLLECTOR"]],
        "kubernetesClusterRole": NotRequired[KubernetesClusterRoleConfigurationTypeDef],
        "clientToken": NotRequired[str],
        "tags": NotRequired[Mapping[str, str]],
    },
)
KubernetesClusterRoleUpdateTypeDef = TypedDict(
    "KubernetesClusterRoleUpdateTypeDef",
    {
        "set": NotRequired[KubernetesClusterRoleConfigurationTypeDef],
        "remove": NotRequired[Mapping[str, Any]],
    },
)


class PentestLogLocationTypeDef(TypedDict):
    logType: NotRequired[Literal["CLOUDWATCH"]]
    cloudWatchLog: NotRequired[PentestCloudWatchLogTypeDef]


class DecisionEvidenceTypeDef(TypedDict):
    mandatoryBaseline: NotRequired[MandatoryBaselineEvidenceTypeDef]
    policyRuleMatch: NotRequired[PolicyRuleMatchEvidenceTypeDef]
    policyException: NotRequired[PolicyExceptionEvidenceTypeDef]


class DestinationTargetTypeDef(TypedDict):
    s3: NotRequired[S3TargetTypeDef]
    github: NotRequired[GitHubTargetTypeDef]
    gitlab: NotRequired[GitLabTargetTypeDef]


class EnvironmentConfigurationOutputTypeDef(TypedDict):
    network: NotRequired[EnvironmentNetworkConfigurationOutputTypeDef]
    scanFrequency: NotRequired[str]
    patchCreationPolicy: NotRequired[PatchCreationPolicyType]
    focusMode: NotRequired[FocusModeType]
    issueBudget: NotRequired[IssueBudgetTypeDef]


class ListEnvironmentsOutputTypeDef(TypedDict):
    items: list[EnvironmentListEntryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


EnvironmentNetworkConfigurationUnionTypeDef = Union[
    EnvironmentNetworkConfigurationTypeDef, EnvironmentNetworkConfigurationOutputTypeDef
]


class EnvironmentSourceConfigurationOutputTypeDef(TypedDict):
    s3Sources: NotRequired[list[EnvironmentS3IntegrationSourceTypeDef]]
    repositorySources: NotRequired[list[EnvironmentRepositorySourceTypeDef]]


class EnvironmentSourceConfigurationTypeDef(TypedDict):
    s3Sources: NotRequired[Sequence[EnvironmentS3IntegrationSourceTypeDef]]
    repositorySources: NotRequired[Sequence[EnvironmentRepositorySourceTypeDef]]


class FindingPostureTypeDef(TypedDict):
    application: NotRequired[str]
    applicationUid: NotRequired[str]
    applicationVersion: NotRequired[str]
    control: NotRequired[str]
    description: NotRequired[str]
    standards: NotRequired[list[str]]
    requirements: NotRequired[list[str]]
    checks: NotRequired[list[FindingComplianceCheckTypeDef]]
    status: NotRequired[str]
    statusId: NotRequired[int]
    remediation: NotRequired[str]
    remediationReferences: NotRequired[list[str]]


class FindingValidationTypeDef(TypedDict):
    verdict: FindingVerdictType
    blockingReason: NotRequired[FindingBlockingReasonType]
    confidence: NotRequired[float]
    rationale: NotRequired[str]
    severityAdjustment: NotRequired[FindingSeverityAdjustmentType]
    mitigatingControls: NotRequired[list[str]]
    preconditions: NotRequired[list[str]]
    evidence: NotRequired[list[FindingEvidenceTypeDef]]


class FindingVulnerabilityTypeDef(TypedDict):
    title: NotRequired[str]
    description: NotRequired[str]
    cweId: NotRequired[str]
    cweCaption: NotRequired[str]
    additionalCweIds: NotRequired[list[str]]
    cveId: NotRequired[str]
    cvssBaseScore: NotRequired[float]
    fixCoverage: NotRequired[str]
    fixCoverageId: NotRequired[int]
    locations: NotRequired[list[FindingLocationTypeDef]]
    remediation: NotRequired[str]
    remediationReferences: NotRequired[list[str]]
    code: NotRequired[str]
    details: NotRequired[str]
    affectedPackages: NotRequired[list[AffectedPackageTypeDef]]


class IssueArtifactItemTypeDef(TypedDict):
    artifactId: str
    artifactType: IssueArtifactTypeType
    mediaType: str
    producer: IssueArtifactProducerSummaryTypeDef
    contentSizeBytes: int
    createdAt: datetime


class GetCodeIssueOutputTypeDef(TypedDict):
    sourceRepository: CodeSourceRepositoryTypeDef
    issueId: str
    issueArn: str
    name: str
    synopsis: str
    severity: IssueSeverityType
    confidence: int
    severityReasoning: str
    summary: str
    findingIds: list[str]
    status: IssueStatusType
    phase: IssuePhaseType
    statusReason: IssueStatusReasonType
    statusMessage: str
    statusUpdatedAt: datetime
    createdAt: datetime
    updatedAt: datetime
    evidenceAvailability: IssueEvidenceAvailabilityType
    patchDelivery: IssuePatchDeliveryTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetCodeScanInputWaitTypeDef(TypedDict):
    environmentId: str
    scanRunId: str
    WaiterConfig: NotRequired[WaiterConfigTypeDef]


class GitHubConfigurationTypeDef(TypedDict):
    authorization: NotRequired[GitHubAuthorizationConfigurationTypeDef]
    organizationName: NotRequired[str]
    accessToken: NotRequired[str]


class ListAssociatedCollectorsInputPaginateTypeDef(TypedDict):
    environmentId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListAssociatedEnvironmentsInputPaginateTypeDef(TypedDict):
    collectorId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListCodeFindingsInputPaginateTypeDef(TypedDict):
    environmentId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListCodeIssueArtifactsInputPaginateTypeDef(TypedDict):
    environmentId: str
    issueId: str
    artifactType: NotRequired[IssueArtifactTypeType]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListCodeIssuesInputPaginateTypeDef(TypedDict):
    environmentId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListCodeScansInputPaginateTypeDef(TypedDict):
    environmentId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListDecisionEvidenceRequestPaginateTypeDef(TypedDict):
    decisionId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListEnvironmentsInputPaginateTypeDef(TypedDict):
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListIntegrationsInputPaginateTypeDef(TypedDict):
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListPentestActorMessagesInputPaginateTypeDef(TypedDict):
    environmentId: str
    pentestId: str
    actorIdentifier: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListPentestDiscoveredEndpointsInputPaginateTypeDef(TypedDict):
    pentestJobId: str
    environmentId: str
    prefix: NotRequired[str]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListPentestFindingsInputPaginateTypeDef(TypedDict):
    environmentId: str
    pentestJobId: NotRequired[str]
    riskLevel: NotRequired[PentestRiskLevelType]
    status: NotRequired[PentestFindingStatusType]
    confidence: NotRequired[PentestConfidenceLevelType]
    name: NotRequired[str]
    riskType: NotRequired[str]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListPentestIntegratedResourcesInputPaginateTypeDef(TypedDict):
    environmentId: str
    integrationId: NotRequired[str]
    resourceType: NotRequired[Literal["CODE_REPOSITORY"]]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListPentestJobTasksInputPaginateTypeDef(TypedDict):
    environmentId: str
    pentestJobId: str
    stepName: NotRequired[PentestStepNameType]
    categoryName: NotRequired[str]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListPentestJobsInputPaginateTypeDef(TypedDict):
    pentestId: str
    environmentId: str
    jobType: NotRequired[PentestJobTypeType]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListPentestThreatModelRunsInputPaginateTypeDef(TypedDict):
    pentestId: str
    environmentId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListPentestThreatsInputPaginateTypeDef(TypedDict):
    pentestThreatModelRunId: str
    environmentId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListPentestsInputPaginateTypeDef(TypedDict):
    environmentId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListSupplyChainPoliciesRequestPaginateTypeDef(TypedDict):
    policyType: NotRequired[SupplyChainPolicyTypeType]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListSupplyChainPolicyExceptionsRequestPaginateTypeDef(TypedDict):
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListTargetDomainsInputPaginateTypeDef(TypedDict):
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListPackageDecisionsRequestPaginateTypeDef(TypedDict):
    completedAfter: NotRequired[TimestampTypeDef]
    completedBefore: NotRequired[TimestampTypeDef]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListPackageDecisionsRequestTypeDef(TypedDict):
    completedAfter: NotRequired[TimestampTypeDef]
    completedBefore: NotRequired[TimestampTypeDef]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class SupplyChainPolicyExceptionTypeDef(TypedDict):
    name: str
    policyArn: str
    ruleIds: Sequence[str]
    package: PackageIdentityTypeDef
    justification: str
    expiresAt: TimestampTypeDef


class ListPackageDecisionsResponseTypeDef(TypedDict):
    decisions: list[PackageDecisionSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListPentestActorMessagesOutputTypeDef(TypedDict):
    messages: list[PentestActorMessageTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListPentestDiscoveredEndpointsOutputTypeDef(TypedDict):
    discoveredEndpoints: list[PentestDiscoveredEndpointTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListPentestFindingsOutputTypeDef(TypedDict):
    findingsSummaries: list[PentestFindingSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListPentestJobTasksOutputTypeDef(TypedDict):
    taskSummaries: list[PentestTaskSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListPentestJobsOutputTypeDef(TypedDict):
    pentestJobSummaries: list[PentestJobSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListPentestThreatModelRunsOutputTypeDef(TypedDict):
    pentestThreatModelRunSummaries: list[PentestThreatModelRunSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListPentestThreatsOutputTypeDef(TypedDict):
    threats: list[PentestThreatSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListPentestsOutputTypeDef(TypedDict):
    pentestSummaries: list[PentestSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListSupplyChainPolicyExceptionsResponseTypeDef(TypedDict):
    exceptions: list[PolicyExceptionSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListTargetDomainsOutputTypeDef(TypedDict):
    targetDomainSummaries: list[TargetDomainSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class PentestActorOutputTypeDef(TypedDict):
    identifier: NotRequired[str]
    uris: NotRequired[list[str]]
    authentication: NotRequired[PentestAuthenticationTypeDef]
    description: NotRequired[str]
    enableEmailMfa: NotRequired[bool]
    mfaForwardingAddress: NotRequired[str]


class PentestActorTypeDef(TypedDict):
    identifier: NotRequired[str]
    uris: NotRequired[Sequence[str]]
    authentication: NotRequired[PentestAuthenticationTypeDef]
    description: NotRequired[str]
    enableEmailMfa: NotRequired[bool]
    mfaForwardingAddress: NotRequired[str]


class PentestAwsResourcesOutputTypeDef(TypedDict):
    vpcs: NotRequired[list[PentestVpcOutputTypeDef]]
    logGroups: NotRequired[list[str]]
    s3Buckets: NotRequired[list[str]]
    secretArns: NotRequired[list[str]]
    lambdaFunctionArns: NotRequired[list[str]]
    iamRoles: NotRequired[list[str]]


class PentestTrustedCaCertificateTypeDef(TypedDict):
    source: PentestCaCertificateSourceTypeDef


class PentestCodeRemediationTaskTypeDef(TypedDict):
    status: PentestCodeRemediationTaskStatusType
    statusReason: NotRequired[str]
    taskDetails: NotRequired[list[PentestCodeRemediationTaskDetailsTypeDef]]


class PentestThreatModelRunTypeDef(TypedDict):
    pentestThreatModelRunId: NotRequired[str]
    pentestId: NotRequired[str]
    environmentId: NotRequired[str]
    title: NotRequired[str]
    status: NotRequired[PentestJobStatusType]
    createdAt: NotRequired[datetime]
    updatedAt: NotRequired[datetime]
    executionStartTime: NotRequired[datetime]
    executionEndTime: NotRequired[datetime]
    sourceCode: NotRequired[list[PentestSourceCodeRepositoryTypeDef]]
    integratedRepositories: NotRequired[list[PentestIntegratedRepositoryTypeDef]]
    documents: NotRequired[list[PentestDocumentInfoTypeDef]]
    errorInformation: NotRequired[PentestErrorInformationTypeDef]
    systemOverview: NotRequired[str]


class PentestIntegratedResourceMetadataTypeDef(TypedDict):
    githubRepository: NotRequired[PentestGitHubRepositoryMetadataTypeDef]
    gitlabRepository: NotRequired[PentestGitLabRepositoryMetadataTypeDef]


class PentestIntegratedResourceTypeDef(TypedDict):
    githubRepository: NotRequired[PentestGitHubRepositoryResourceTypeDef]
    gitlabRepository: NotRequired[PentestGitLabRepositoryResourceTypeDef]


class PentestProviderResourceCapabilitiesTypeDef(TypedDict):
    github: NotRequired[PentestGitHubResourceCapabilitiesTypeDef]
    gitlab: NotRequired[PentestGitLabResourceCapabilitiesTypeDef]


class PentestNetworkTrafficConfigOutputTypeDef(TypedDict):
    rules: NotRequired[list[PentestNetworkTrafficRuleTypeDef]]
    customHeaders: NotRequired[list[PentestCustomHeaderTypeDef]]


class PentestNetworkTrafficConfigTypeDef(TypedDict):
    rules: NotRequired[Sequence[PentestNetworkTrafficRuleTypeDef]]
    customHeaders: NotRequired[Sequence[PentestCustomHeaderTypeDef]]


class PentestThreatTypeDef(TypedDict):
    threatId: NotRequired[str]
    pentestThreatModelRunId: NotRequired[str]
    title: NotRequired[str]
    statement: NotRequired[str]
    severity: NotRequired[PentestThreatSeverityType]
    status: NotRequired[PentestThreatStatusType]
    threatSource: NotRequired[str]
    prerequisites: NotRequired[str]
    threatAction: NotRequired[str]
    threatImpact: NotRequired[str]
    impactedAssets: NotRequired[list[str]]
    anchor: NotRequired[PentestThreatAnchorShapeTypeDef]
    evidence: NotRequired[list[PentestThreatEvidenceShapeTypeDef]]
    stride: NotRequired[list[StrideCategoryType]]
    recommendation: NotRequired[str]
    createdBy: NotRequired[PentestThreatActorType]
    createdAt: NotRequired[datetime]
    updatedAt: NotRequired[datetime]


class PentestVerificationScriptTypeDef(TypedDict):
    scriptType: NotRequired[str]
    scriptUrl: NotRequired[str]
    instructions: NotRequired[str]
    envVars: NotRequired[list[PentestVerificationScriptEnvVarTypeDef]]


PentestVpcConfigUnionTypeDef = Union[PentestVpcConfigTypeDef, PentestVpcConfigOutputTypeDef]
PentestVpcUnionTypeDef = Union[PentestVpcTypeDef, PentestVpcOutputTypeDef]


class PerFindingResultTypeDef(TypedDict):
    findingId: str
    exploitable: ExploitabilityVerdictType
    confidence: NotRequired[float]
    flowVerdicts: NotRequired[list[FlowVerdictTypeDef]]
    reasoningChain: NotRequired[list[ReasoningStepTypeDef]]
    exploitArtifact: NotRequired[ValidationExploitArtifactTypeDef]


class PolicyListEntryTypeDef(TypedDict):
    policy: NotRequired[PolicySummaryTypeDef]
    managedPolicy: NotRequired[ManagedPolicySummaryTypeDef]


class ProviderDetailsTypeDef(TypedDict):
    github: NotRequired[GitHubDetailsTypeDef]
    gitlab: NotRequired[GitLabDetailsTypeDef]
    s3: NotRequired[S3DetailsTypeDef]


class SignalImpactDimensionsTypeDef(TypedDict):
    attackerGains: NotRequired[SignalAttackerGainsDimensionTypeDef]
    blastRadius: NotRequired[SignalBlastRadiusDimensionTypeDef]
    targetValue: NotRequired[SignalTargetValueDimensionTypeDef]


class SignalPreconditionsTypeDef(TypedDict):
    reachableFromAttacker: NotRequired[SignalPreconditionTypeDef]
    configurationNeeded: NotRequired[SignalPreconditionTypeDef]
    accessLevel: NotRequired[SignalAccessPreconditionTypeDef]
    userInteractionRequired: NotRequired[SignalPreconditionTypeDef]


class TargetDomainVerificationDetailsTypeDef(TypedDict):
    method: NotRequired[DomainVerificationMethodType]
    dnsTxt: NotRequired[TargetDomainDnsVerificationTypeDef]
    httpRoute: NotRequired[TargetDomainHttpVerificationTypeDef]


class UpdateProviderConfigurationTypeDef(TypedDict):
    s3: NotRequired[UpdateS3ConfigurationTypeDef]


class ValidationProofCodeTypeDef(TypedDict):
    proofCode: list[ValidationProofMaterialTypeDef]
    command: NotRequired[str]
    workingDirectory: NotRequired[str]


class ValidationSourceAnalysisTypeDef(TypedDict):
    summary: str
    inferredEffect: NotRequired[ExploitEffectType]
    diagram: NotRequired[str]
    references: NotRequired[list[ValidationSourceReferenceTypeDef]]


class ListCodeFindingsOutputTypeDef(TypedDict):
    items: list[FindingSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListCodeIssuesOutputTypeDef(TypedDict):
    items: list[IssueSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


ConditionOutputTypeDef = TypedDict(
    "ConditionOutputTypeDef",
    {
        "signal": SignalType,
        "operator": OperatorType,
        "value": NotRequired[ConditionValueOutputTypeDef],
    },
)
ConditionTypeDef = TypedDict(
    "ConditionTypeDef",
    {
        "signal": SignalType,
        "operator": OperatorType,
        "value": NotRequired[ConditionValueTypeDef],
    },
)
CreateSupplyChainPolicyExceptionResponseTypeDef = TypedDict(
    "CreateSupplyChainPolicyExceptionResponseTypeDef",
    {
        "id": str,
        "arn": str,
        "exception": SupplyChainPolicyExceptionOutputTypeDef,
        "status": ExceptionStatusType,
        "createdAt": datetime,
        "updatedAt": datetime,
        "tags": dict[str, str],
        "ResponseMetadata": ResponseMetadataTypeDef,
    },
)
GetSupplyChainPolicyExceptionResponseTypeDef = TypedDict(
    "GetSupplyChainPolicyExceptionResponseTypeDef",
    {
        "id": str,
        "arn": str,
        "exception": SupplyChainPolicyExceptionOutputTypeDef,
        "status": ExceptionStatusType,
        "createdAt": datetime,
        "updatedAt": datetime,
        "tags": dict[str, str],
        "ResponseMetadata": ResponseMetadataTypeDef,
    },
)
UpdateSupplyChainPolicyExceptionResponseTypeDef = TypedDict(
    "UpdateSupplyChainPolicyExceptionResponseTypeDef",
    {
        "id": str,
        "arn": str,
        "exception": SupplyChainPolicyExceptionOutputTypeDef,
        "status": ExceptionStatusType,
        "createdAt": datetime,
        "updatedAt": datetime,
        "ResponseMetadata": ResponseMetadataTypeDef,
    },
)


class UpdateCollectorInputTypeDef(TypedDict):
    collectorId: str
    name: NotRequired[str]
    kubernetesClusterRole: NotRequired[KubernetesClusterRoleUpdateTypeDef]


class PentestTaskTypeDef(TypedDict):
    taskId: str
    categories: NotRequired[list[PentestCategoryTypeDef]]
    environmentId: NotRequired[str]
    pentestId: NotRequired[str]
    pentestJobId: NotRequired[str]
    title: NotRequired[str]
    description: NotRequired[str]
    riskType: NotRequired[PentestRiskTypeType]
    createdAt: NotRequired[datetime]
    updatedAt: NotRequired[datetime]
    executionStatus: NotRequired[PentestTaskExecutionStatusType]
    logsLocation: NotRequired[PentestLogLocationTypeDef]
    taskHours: NotRequired[float]


class ListDecisionEvidenceResponseTypeDef(TypedDict):
    evidence: list[DecisionEvidenceTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class PatchDeliveryTypeDef(TypedDict):
    status: DeliveryStatusType
    updatedAt: datetime
    target: NotRequired[DestinationTargetTypeDef]
    changeRequest: NotRequired[DeliveredChangeRequestTypeDef]


class EnvironmentConfigurationTypeDef(TypedDict):
    network: NotRequired[EnvironmentNetworkConfigurationUnionTypeDef]
    scanFrequency: NotRequired[str]
    patchCreationPolicy: NotRequired[PatchCreationPolicyType]
    focusMode: NotRequired[FocusModeType]
    issueBudget: NotRequired[IssueBudgetTypeDef]


class CodeConfigurationDetailsTypeDef(TypedDict):
    collectorDetails: NotRequired[CollectorDetailsTypeDef]
    sourceConfiguration: NotRequired[EnvironmentSourceConfigurationOutputTypeDef]
    environmentConfiguration: NotRequired[EnvironmentConfigurationOutputTypeDef]
    latestScan: NotRequired[CodeScanSummaryTypeDef]


EnvironmentSourceConfigurationUnionTypeDef = Union[
    EnvironmentSourceConfigurationTypeDef, EnvironmentSourceConfigurationOutputTypeDef
]
GetCodeFindingOutputTypeDef = TypedDict(
    "GetCodeFindingOutputTypeDef",
    {
        "type": FindingTypeType,
        "title": str,
        "severity": FindingSeverityIdType,
        "summary": str,
        "detailedDescription": str,
        "category": str,
        "subCategory": str,
        "cweIds": list[str],
        "owaspCategory": str,
        "mitigation": str,
        "filePath": str,
        "lineNumber": int,
        "cveId": str,
        "cvssBaseScore": float,
        "affectedPackages": list[AffectedPackageTypeDef],
        "vulnerableCode": str,
        "relevantInputs": list[str],
        "stepsToReproduce": list[str],
        "validation": FindingValidationTypeDef,
        "endLine": int,
        "mitreTechniques": list[str],
        "remediationReferences": list[str],
        "ocsfClass": FindingOcsfClassType,
        "ocsfSchemaVersion": str,
        "productName": str,
        "productVendorName": str,
        "productVersion": str,
        "sourceStatus": str,
        "sourceStatusId": int,
        "firstSeenAt": datetime,
        "findingTypes": list[str],
        "vulnerabilities": list[FindingVulnerabilityTypeDef],
        "resources": list[FindingResourceTypeDef],
        "posture": FindingPostureTypeDef,
        "findingId": str,
        "findingArn": str,
        "environmentId": str,
        "source": str,
        "sourceFindingId": str,
        "reportedAt": datetime,
        "status": FindingStatusType,
        "statusUpdatedAt": datetime,
        "createdAt": datetime,
        "scanRunId": str,
        "statusMessage": str,
        "discardReason": FindingDiscardReasonType,
        "discardReasoning": str,
        "duplicateOfIssueId": str,
        "createdIssueId": str,
        "completedAt": datetime,
        "sourceRepository": CodeSourceRepositoryTypeDef,
        "notPursuedReason": NotPursuedReasonType,
        "ResponseMetadata": ResponseMetadataTypeDef,
    },
)


class ListCodeIssueArtifactsOutputTypeDef(TypedDict):
    items: list[IssueArtifactItemTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ProviderConfigurationTypeDef(TypedDict):
    github: NotRequired[GitHubConfigurationTypeDef]
    gitlab: NotRequired[GitLabConfigurationTypeDef]
    s3: NotRequired[S3ConfigurationTypeDef]


SupplyChainPolicyExceptionUnionTypeDef = Union[
    SupplyChainPolicyExceptionTypeDef, SupplyChainPolicyExceptionOutputTypeDef
]


class PentestConfigurationDetailsTypeDef(TypedDict):
    awsResources: NotRequired[PentestAwsResourcesOutputTypeDef]
    targetDomainIds: NotRequired[list[str]]
    updatedAt: NotRequired[datetime]


class PentestAssetsOutputTypeDef(TypedDict):
    endpoints: NotRequired[list[PentestEndpointTypeDef]]
    actors: NotRequired[list[PentestActorOutputTypeDef]]
    documents: NotRequired[list[PentestDocumentInfoTypeDef]]
    sourceCode: NotRequired[list[PentestSourceCodeRepositoryTypeDef]]
    integratedRepositories: NotRequired[list[PentestIntegratedRepositoryTypeDef]]
    trustedCaCertificates: NotRequired[list[PentestTrustedCaCertificateTypeDef]]
    clientCertificates: NotRequired[list[PentestClientCertificateOutputTypeDef]]


class PentestAssetsTypeDef(TypedDict):
    endpoints: NotRequired[Sequence[PentestEndpointTypeDef]]
    actors: NotRequired[Sequence[PentestActorTypeDef]]
    documents: NotRequired[Sequence[PentestDocumentInfoTypeDef]]
    sourceCode: NotRequired[Sequence[PentestSourceCodeRepositoryTypeDef]]
    integratedRepositories: NotRequired[Sequence[PentestIntegratedRepositoryTypeDef]]
    trustedCaCertificates: NotRequired[Sequence[PentestTrustedCaCertificateTypeDef]]
    clientCertificates: NotRequired[Sequence[PentestClientCertificateTypeDef]]


class BatchGetPentestThreatModelRunsOutputTypeDef(TypedDict):
    pentestThreatModelRuns: list[PentestThreatModelRunTypeDef]
    notFound: list[str]
    ResponseMetadata: ResponseMetadataTypeDef


class PentestIntegratedResourceInputItemTypeDef(TypedDict):
    resource: PentestIntegratedResourceTypeDef
    capabilities: NotRequired[PentestProviderResourceCapabilitiesTypeDef]


class PentestIntegratedResourceSummaryTypeDef(TypedDict):
    integrationId: str
    resource: PentestIntegratedResourceMetadataTypeDef
    capabilities: NotRequired[PentestProviderResourceCapabilitiesTypeDef]


class PentestJobTypeDef(TypedDict):
    endpoints: NotRequired[list[PentestEndpointTypeDef]]
    actors: NotRequired[list[PentestActorOutputTypeDef]]
    documents: NotRequired[list[PentestDocumentInfoTypeDef]]
    sourceCode: NotRequired[list[PentestSourceCodeRepositoryTypeDef]]
    executionContext: NotRequired[list[PentestExecutionContextTypeDef]]
    trustedCaCertificates: NotRequired[list[PentestTrustedCaCertificateTypeDef]]
    clientCertificates: NotRequired[list[PentestClientCertificateOutputTypeDef]]
    steps: NotRequired[list[PentestStepTypeDef]]
    pentestJobId: NotRequired[str]
    pentestId: NotRequired[str]
    status: NotRequired[PentestJobStatusType]
    createdAt: NotRequired[datetime]
    updatedAt: NotRequired[datetime]
    title: NotRequired[str]
    excludeRiskTypes: NotRequired[list[PentestRiskTypeType]]
    serviceRole: NotRequired[str]
    logConfig: NotRequired[PentestCloudWatchLogTypeDef]
    vpcConfig: NotRequired[PentestVpcConfigOutputTypeDef]
    networkTrafficConfig: NotRequired[PentestNetworkTrafficConfigOutputTypeDef]
    overview: NotRequired[str]
    errorInformation: NotRequired[PentestErrorInformationTypeDef]
    integratedRepositories: NotRequired[list[PentestIntegratedRepositoryTypeDef]]
    codeRemediationStrategy: NotRequired[PentestCodeRemediationStrategyType]
    cleanUpStrategy: NotRequired[PentestCleanUpStrategyType]
    maxTaskHours: NotRequired[float]
    disableManagedSkills: NotRequired[list[PentestSkillTypeType]]
    jobType: NotRequired[PentestJobTypeType]
    selectedFindingIds: NotRequired[list[str]]
    pentestThreatModelRunId: NotRequired[str]


PentestNetworkTrafficConfigUnionTypeDef = Union[
    PentestNetworkTrafficConfigTypeDef, PentestNetworkTrafficConfigOutputTypeDef
]


class BatchGetPentestThreatsOutputTypeDef(TypedDict):
    threats: list[PentestThreatTypeDef]
    notFound: list[str]
    ResponseMetadata: ResponseMetadataTypeDef


class PentestFindingTypeDef(TypedDict):
    environmentId: str
    findingId: str
    pentestId: NotRequired[str]
    pentestJobId: NotRequired[str]
    taskId: NotRequired[str]
    name: NotRequired[str]
    description: NotRequired[str]
    status: NotRequired[PentestFindingStatusType]
    riskType: NotRequired[str]
    riskLevel: NotRequired[PentestRiskLevelType]
    riskScore: NotRequired[str]
    reasoning: NotRequired[str]
    confidence: NotRequired[PentestConfidenceLevelType]
    attackScript: NotRequired[str]
    codeRemediationTask: NotRequired[PentestCodeRemediationTaskTypeDef]
    lastUpdatedBy: NotRequired[str]
    createdAt: NotRequired[datetime]
    updatedAt: NotRequired[datetime]
    remediationCode: NotRequired[str]
    customerNote: NotRequired[str]
    verificationScript: NotRequired[PentestVerificationScriptTypeDef]
    validationStatus: NotRequired[PentestFindingValidationStatusType]
    alignmentRationale: NotRequired[str]
    originalFindingId: NotRequired[str]
    revalidationJobIds: NotRequired[list[str]]


class PentestAwsResourcesTypeDef(TypedDict):
    vpcs: NotRequired[Sequence[PentestVpcUnionTypeDef]]
    logGroups: NotRequired[Sequence[str]]
    s3Buckets: NotRequired[Sequence[str]]
    secretArns: NotRequired[Sequence[str]]
    lambdaFunctionArns: NotRequired[Sequence[str]]
    iamRoles: NotRequired[Sequence[str]]


class ListSupplyChainPoliciesResponseTypeDef(TypedDict):
    policies: list[PolicyListEntryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class GetIntegrationOutputTypeDef(TypedDict):
    integrationId: str
    integrationArn: str
    name: str
    integrationType: IntegrationTypeType
    providerDetails: ProviderDetailsTypeDef
    createdAt: datetime
    updatedAt: datetime
    kmsKeyId: str
    tags: dict[str, str]
    ResponseMetadata: ResponseMetadataTypeDef


class IntegrationSummaryTypeDef(TypedDict):
    integrationId: str
    integrationArn: str
    name: str
    integrationType: IntegrationTypeType
    providerDetails: ProviderDetailsTypeDef
    createdAt: datetime
    updatedAt: datetime
    kmsKeyId: NotRequired[str]


class UpdateIntegrationOutputTypeDef(TypedDict):
    integrationId: str
    integrationArn: str
    name: str
    integrationType: IntegrationTypeType
    providerDetails: ProviderDetailsTypeDef
    createdAt: datetime
    updatedAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class PrevalidationSignalTypeDef(TypedDict):
    subjectRef: NotRequired[str]
    dimension: NotRequired[SignalDimensionType]
    signalStrength: NotRequired[SignalStrengthType]
    conclusion: NotRequired[str]
    producerId: NotRequired[str]
    producerVersion: NotRequired[str]
    confidence: NotRequired[float]
    confidenceReasoning: NotRequired[SignalConfidenceReasoningTypeDef]
    computed: NotRequired[SignalComputationTypeDef]
    preconditions: NotRequired[SignalPreconditionsTypeDef]
    impactDimensions: NotRequired[SignalImpactDimensionsTypeDef]
    exploitability: NotRequired[SignalExploitabilityTypeDef]


class CreateTargetDomainOutputTypeDef(TypedDict):
    targetDomainId: str
    domainName: str
    verificationStatus: TargetDomainStatusType
    verificationStatusReason: str
    verificationDetails: TargetDomainVerificationDetailsTypeDef
    createdAt: datetime
    verifiedAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class TargetDomainTypeDef(TypedDict):
    targetDomainId: str
    domainName: str
    createdAt: NotRequired[datetime]
    verifiedAt: NotRequired[datetime]
    verificationStatus: NotRequired[TargetDomainStatusType]
    verificationStatusReason: NotRequired[str]
    verificationDetails: NotRequired[TargetDomainVerificationDetailsTypeDef]


class UpdateTargetDomainOutputTypeDef(TypedDict):
    targetDomainId: str
    domainName: str
    verificationStatus: TargetDomainStatusType
    verificationStatusReason: str
    verificationDetails: TargetDomainVerificationDetailsTypeDef
    createdAt: datetime
    verifiedAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateIntegrationInputTypeDef(TypedDict):
    integrationId: str
    providerConfiguration: UpdateProviderConfigurationTypeDef


class ValidationExecutedProofTypeDef(TypedDict):
    code: ValidationProofCodeTypeDef
    output: NotRequired[ValidationProofOutputTypeDef]
    observedEffect: NotRequired[ExploitEffectType]
    setting: NotRequired[ValidationProofSettingTypeDef]
    resultMaterials: NotRequired[list[ValidationProofResultMaterialTypeDef]]


class DenyWhenOutputTypeDef(TypedDict):
    allOf: list[ConditionOutputTypeDef]


class DenyWhenTypeDef(TypedDict):
    allOf: Sequence[ConditionTypeDef]


class BatchGetPentestJobTasksOutputTypeDef(TypedDict):
    tasks: list[PentestTaskTypeDef]
    notFound: list[str]
    ResponseMetadata: ResponseMetadataTypeDef


PatchBodyTypeDef = TypedDict(
    "PatchBodyTypeDef",
    {
        "patch": str,
        "patchSha256": str,
        "sizeBytes": int,
        "format": NotRequired[PatchFormatType],
        "repositoryName": NotRequired[str],
        "delivery": NotRequired[PatchDeliveryTypeDef],
    },
)
EnvironmentConfigurationUnionTypeDef = Union[
    EnvironmentConfigurationTypeDef, EnvironmentConfigurationOutputTypeDef
]


class CreateIntegrationInputTypeDef(TypedDict):
    name: str
    providerConfiguration: ProviderConfigurationTypeDef
    clientToken: NotRequired[str]
    kmsKeyId: NotRequired[str]
    tags: NotRequired[Mapping[str, str]]


class CreateSupplyChainPolicyExceptionRequestTypeDef(TypedDict):
    exception: SupplyChainPolicyExceptionUnionTypeDef
    tags: NotRequired[Mapping[str, str]]
    clientToken: NotRequired[str]


UpdateSupplyChainPolicyExceptionRequestTypeDef = TypedDict(
    "UpdateSupplyChainPolicyExceptionRequestTypeDef",
    {
        "id": str,
        "exception": SupplyChainPolicyExceptionUnionTypeDef,
    },
)


class EnvironmentConfigurationDetailsTypeDef(TypedDict):
    codeConfiguration: NotRequired[CodeConfigurationDetailsTypeDef]
    pentestConfiguration: NotRequired[PentestConfigurationDetailsTypeDef]


class CreatePentestOutputTypeDef(TypedDict):
    pentestId: str
    title: str
    createdAt: datetime
    updatedAt: datetime
    assets: PentestAssetsOutputTypeDef
    excludeRiskTypes: list[PentestRiskTypeType]
    logConfig: PentestCloudWatchLogTypeDef
    serviceRole: str
    environmentId: str
    cleanUpStrategy: PentestCleanUpStrategyType
    maxTaskHours: float
    ResponseMetadata: ResponseMetadataTypeDef


class PentestTypeDef(TypedDict):
    pentestId: str
    title: str
    assets: PentestAssetsOutputTypeDef
    environmentId: str
    createdAt: NotRequired[datetime]
    updatedAt: NotRequired[datetime]
    excludeRiskTypes: NotRequired[list[PentestRiskTypeType]]
    serviceRole: NotRequired[str]
    logConfig: NotRequired[PentestCloudWatchLogTypeDef]
    vpcConfig: NotRequired[PentestVpcConfigOutputTypeDef]
    networkTrafficConfig: NotRequired[PentestNetworkTrafficConfigOutputTypeDef]
    codeRemediationStrategy: NotRequired[PentestCodeRemediationStrategyType]
    threatModelingStrategy: NotRequired[PentestThreatModelingStrategyType]
    cleanUpStrategy: NotRequired[PentestCleanUpStrategyType]
    disableManagedSkills: NotRequired[list[PentestSkillTypeType]]
    maxTaskHours: NotRequired[float]


class UpdatePentestOutputTypeDef(TypedDict):
    pentestId: str
    title: str
    createdAt: datetime
    updatedAt: datetime
    assets: PentestAssetsOutputTypeDef
    excludeRiskTypes: list[PentestRiskTypeType]
    logConfig: PentestCloudWatchLogTypeDef
    environmentId: str
    serviceRole: str
    cleanUpStrategy: PentestCleanUpStrategyType
    maxTaskHours: float
    ResponseMetadata: ResponseMetadataTypeDef


PentestAssetsUnionTypeDef = Union[PentestAssetsTypeDef, PentestAssetsOutputTypeDef]


class UpdatePentestIntegratedResourcesInputTypeDef(TypedDict):
    environmentId: str
    integrationId: str
    items: Sequence[PentestIntegratedResourceInputItemTypeDef]


class ListPentestIntegratedResourcesOutputTypeDef(TypedDict):
    integratedResourceSummaries: list[PentestIntegratedResourceSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class BatchGetPentestJobsOutputTypeDef(TypedDict):
    pentestJobs: list[PentestJobTypeDef]
    notFound: list[str]
    ResponseMetadata: ResponseMetadataTypeDef


class BatchGetPentestFindingsOutputTypeDef(TypedDict):
    findings: list[PentestFindingTypeDef]
    notFound: list[str]
    ResponseMetadata: ResponseMetadataTypeDef


PentestAwsResourcesUnionTypeDef = Union[
    PentestAwsResourcesTypeDef, PentestAwsResourcesOutputTypeDef
]


class ListIntegrationsOutputTypeDef(TypedDict):
    items: list[IntegrationSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class PrevalidationSignalsBodyTypeDef(TypedDict):
    producedBy: NotRequired[str]
    signals: NotRequired[list[PrevalidationSignalTypeDef]]


class BatchGetTargetDomainsOutputTypeDef(TypedDict):
    targetDomains: list[TargetDomainTypeDef]
    notFound: list[str]
    ResponseMetadata: ResponseMetadataTypeDef


class ValidationEvidenceBodyTypeDef(TypedDict):
    exploitable: ExploitabilityVerdictType
    terminalStatus: NotRequired[ValidationTerminalStatusType]
    flowVerdicts: NotRequired[list[FlowVerdictTypeDef]]
    attackFlowsConfirmed: NotRequired[list[str]]
    exploitArtifact: NotRequired[ValidationExploitArtifactTypeDef]
    executedProof: NotRequired[ValidationExecutedProofTypeDef]
    sourceAnalysis: NotRequired[ValidationSourceAnalysisTypeDef]
    perFindingResults: NotRequired[list[PerFindingResultTypeDef]]


class RuleOutputTypeDef(TypedDict):
    ruleId: str
    enforcementMode: PolicyEnforcementModeType
    denyWhen: DenyWhenOutputTypeDef


class RuleTypeDef(TypedDict):
    ruleId: str
    enforcementMode: PolicyEnforcementModeType
    denyWhen: DenyWhenTypeDef


class CreateCodeConfigurationTypeDef(TypedDict):
    sourceConfiguration: NotRequired[EnvironmentSourceConfigurationUnionTypeDef]
    environmentConfiguration: NotRequired[EnvironmentConfigurationUnionTypeDef]


class UpdateCodeConfigurationTypeDef(TypedDict):
    sourceConfiguration: NotRequired[EnvironmentSourceConfigurationUnionTypeDef]
    environmentConfiguration: NotRequired[EnvironmentConfigurationUnionTypeDef]


class GetEnvironmentOutputTypeDef(TypedDict):
    environmentId: str
    environmentArn: str
    name: str
    status: Literal["ACTIVE"]
    statusMessage: str
    statusUpdatedAt: datetime
    createdAt: datetime
    updatedAt: datetime
    configuration: EnvironmentConfigurationDetailsTypeDef
    tags: dict[str, str]
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateEnvironmentOutputTypeDef(TypedDict):
    environmentId: str
    environmentArn: str
    name: str
    status: Literal["ACTIVE"]
    statusMessage: str
    statusUpdatedAt: datetime
    createdAt: datetime
    configuration: EnvironmentConfigurationDetailsTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class BatchDeletePentestsOutputTypeDef(TypedDict):
    deleted: list[PentestTypeDef]
    failed: list[DeletePentestFailureTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class BatchGetPentestsOutputTypeDef(TypedDict):
    pentests: list[PentestTypeDef]
    notFound: list[str]
    ResponseMetadata: ResponseMetadataTypeDef


class CreatePentestInputTypeDef(TypedDict):
    title: str
    environmentId: str
    assets: NotRequired[PentestAssetsUnionTypeDef]
    excludeRiskTypes: NotRequired[Sequence[PentestRiskTypeType]]
    serviceRole: NotRequired[str]
    logConfig: NotRequired[PentestCloudWatchLogTypeDef]
    networkTrafficConfig: NotRequired[PentestNetworkTrafficConfigUnionTypeDef]
    codeRemediationStrategy: NotRequired[PentestCodeRemediationStrategyType]
    threatModelingStrategy: NotRequired[PentestThreatModelingStrategyType]
    cleanUpStrategy: NotRequired[PentestCleanUpStrategyType]
    disableManagedSkills: NotRequired[Sequence[PentestSkillTypeType]]
    vpcConfig: NotRequired[PentestVpcConfigUnionTypeDef]
    maxTaskHours: NotRequired[float]


class UpdatePentestInputTypeDef(TypedDict):
    pentestId: str
    environmentId: str
    title: NotRequired[str]
    assets: NotRequired[PentestAssetsUnionTypeDef]
    excludeRiskTypes: NotRequired[Sequence[PentestRiskTypeType]]
    serviceRole: NotRequired[str]
    logConfig: NotRequired[PentestCloudWatchLogTypeDef]
    networkTrafficConfig: NotRequired[PentestNetworkTrafficConfigUnionTypeDef]
    codeRemediationStrategy: NotRequired[PentestCodeRemediationStrategyType]
    threatModelingStrategy: NotRequired[PentestThreatModelingStrategyType]
    cleanUpStrategy: NotRequired[PentestCleanUpStrategyType]
    disableManagedSkills: NotRequired[Sequence[PentestSkillTypeType]]
    vpcConfig: NotRequired[PentestVpcConfigUnionTypeDef]
    maxTaskHours: NotRequired[float]


class PentestConfigurationInputTypeDef(TypedDict):
    awsResources: NotRequired[PentestAwsResourcesUnionTypeDef]
    targetDomainIds: NotRequired[Sequence[str]]


class IssueArtifactBodyTypeDef(TypedDict):
    validationEvidence: NotRequired[ValidationEvidenceBodyTypeDef]
    prevalidationSignals: NotRequired[PrevalidationSignalsBodyTypeDef]
    remediationProposal: NotRequired[RemediationProposalBodyTypeDef]
    patch: NotRequired[PatchBodyTypeDef]
    raw: NotRequired[str]


class SupplyChainPolicyOutputTypeDef(TypedDict):
    name: str
    rules: list[RuleOutputTypeDef]
    description: NotRequired[str]


class SupplyChainPolicyTypeDef(TypedDict):
    name: str
    rules: Sequence[RuleTypeDef]
    description: NotRequired[str]


class CreateEnvironmentConfigurationTypeDef(TypedDict):
    codeConfiguration: NotRequired[CreateCodeConfigurationTypeDef]
    pentestConfiguration: NotRequired[PentestConfigurationInputTypeDef]


class UpdateEnvironmentConfigurationTypeDef(TypedDict):
    codeConfiguration: NotRequired[UpdateCodeConfigurationTypeDef]
    pentestConfiguration: NotRequired[PentestConfigurationInputTypeDef]


class GetCodeIssueArtifactOutputTypeDef(TypedDict):
    artifactId: str
    artifactType: IssueArtifactTypeType
    mediaType: str
    body: IssueArtifactBodyTypeDef
    metadata: dict[str, Any]
    producer: IssueArtifactProducerSummaryTypeDef
    createdAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


CreateSupplyChainPolicyResponseTypeDef = TypedDict(
    "CreateSupplyChainPolicyResponseTypeDef",
    {
        "id": str,
        "arn": str,
        "policy": SupplyChainPolicyOutputTypeDef,
        "createdAt": datetime,
        "updatedAt": datetime,
        "tags": dict[str, str],
        "ResponseMetadata": ResponseMetadataTypeDef,
    },
)
GetSupplyChainManagedPolicyResponseTypeDef = TypedDict(
    "GetSupplyChainManagedPolicyResponseTypeDef",
    {
        "id": str,
        "arn": str,
        "managedBy": str,
        "policy": SupplyChainPolicyOutputTypeDef,
        "ResponseMetadata": ResponseMetadataTypeDef,
    },
)
GetSupplyChainPolicyResponseTypeDef = TypedDict(
    "GetSupplyChainPolicyResponseTypeDef",
    {
        "id": str,
        "arn": str,
        "policy": SupplyChainPolicyOutputTypeDef,
        "createdAt": datetime,
        "updatedAt": datetime,
        "tags": dict[str, str],
        "ResponseMetadata": ResponseMetadataTypeDef,
    },
)
UpdateSupplyChainPolicyResponseTypeDef = TypedDict(
    "UpdateSupplyChainPolicyResponseTypeDef",
    {
        "id": str,
        "arn": str,
        "policy": SupplyChainPolicyOutputTypeDef,
        "createdAt": datetime,
        "updatedAt": datetime,
        "ResponseMetadata": ResponseMetadataTypeDef,
    },
)
SupplyChainPolicyUnionTypeDef = Union[SupplyChainPolicyTypeDef, SupplyChainPolicyOutputTypeDef]


class CreateEnvironmentInputTypeDef(TypedDict):
    name: str
    configuration: NotRequired[CreateEnvironmentConfigurationTypeDef]
    tags: NotRequired[Mapping[str, str]]


class UpdateEnvironmentInputTypeDef(TypedDict):
    environmentId: str
    name: NotRequired[str]
    configuration: NotRequired[UpdateEnvironmentConfigurationTypeDef]


class CreateSupplyChainPolicyRequestTypeDef(TypedDict):
    policy: SupplyChainPolicyUnionTypeDef
    tags: NotRequired[Mapping[str, str]]
    clientToken: NotRequired[str]


UpdateSupplyChainPolicyRequestTypeDef = TypedDict(
    "UpdateSupplyChainPolicyRequestTypeDef",
    {
        "id": str,
        "policy": SupplyChainPolicyUnionTypeDef,
    },
)
