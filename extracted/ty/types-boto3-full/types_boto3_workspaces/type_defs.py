"""
Type annotations for workspaces service type definitions.

[Documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/type_defs/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from types_boto3_workspaces.type_defs import AcceptAccountLinkInvitationRequestTypeDef

    data: AcceptAccountLinkInvitationRequestTypeDef = ...
    ```
"""

from __future__ import annotations

import sys
from collections.abc import Mapping, Sequence
from datetime import datetime
from typing import IO, Any, Union

from botocore.response import StreamingBody

from .literals import (
    AccessPropertyValueType,
    AccountLinkStatusEnumType,
    AGAModeForDirectoryEnumType,
    AGAModeForWorkSpaceEnumType,
    AGAPreferredProtocolForDirectoryType,
    AGAPreferredProtocolForWorkSpaceType,
    AgenticAccountSetupErrorCodeType,
    AgenticAccountSetupStatusType,
    AgenticConnectorActivationStatusType,
    AgenticConnectorAuthTypeType,
    AgenticConnectorServerTypeType,
    AgenticConnectorTargetActivationStatusType,
    AgenticContextTypeType,
    AgenticManagementModeType,
    AgenticRuntimeErrorCodeType,
    AgenticRuntimeStatusType,
    ApplicationAssociatedResourceTypeType,
    ApplicationSettingsStatusEnumType,
    ApplicationType,
    AssociationErrorCodeType,
    AssociationStateType,
    AssociationStatusType,
    BundleTypeType,
    CertificateBasedAuthStatusEnumType,
    ClientDeviceTypeType,
    ComputeType,
    ConnectionAliasStateType,
    ConnectionStateType,
    CustomImageProtocolType,
    CustomWorkspaceImageImportStateType,
    DataReplicationType,
    DedicatedTenancyAccountTypeType,
    DedicatedTenancyModificationStateEnumType,
    DedicatedTenancySupportResultEnumType,
    DeletableSamlPropertyType,
    DescribeWorkspaceDirectoriesFilterNameType,
    DescribeWorkspacesPoolsFilterOperatorType,
    EndpointEncryptionModeType,
    EnforcedPolicySyncStatusType,
    ImageComputeTypeType,
    ImageTypeType,
    ImageValidationModeType,
    LogUploadEnumType,
    ModificationResourceEnumType,
    ModificationStateEnumType,
    OperatingSystemNameType,
    OperatingSystemTypeType,
    OSVersionType,
    PoolsRunningModeType,
    ProtocolType,
    ReconnectEnumType,
    ResourceOwnerTypeType,
    RunningModeType,
    SamlStatusEnumType,
    SessionConnectionStateType,
    SnapshotPropertyNameType,
    StandbyWorkspaceRelationshipTypeType,
    StorageConnectorStatusEnumType,
    StreamingExperiencePreferredProtocolEnumType,
    TargetWorkspaceStateType,
    TenancyType,
    UserIdentityTypeType,
    UserSettingActionEnumType,
    UserSettingPermissionEnumType,
    WorkSpaceApplicationLicenseTypeType,
    WorkSpaceApplicationStateType,
    WorkspaceBundleStateType,
    WorkspaceCategoryType,
    WorkspaceDirectoryStateType,
    WorkspaceDirectoryTypeType,
    WorkspaceImageErrorDetailCodeType,
    WorkspaceImageIngestionProcessType,
    WorkspaceImageRequiredTenancyType,
    WorkspaceImageStateType,
    WorkspaceOSUserModeType,
    WorkspacesPoolErrorCodeType,
    WorkspacesPoolStateType,
    WorkspaceStateType,
    WorkspaceTypeType,
)

if sys.version_info >= (3, 12):
    from typing import Literal, NotRequired, TypedDict
else:
    from typing_extensions import Literal, NotRequired, TypedDict


__all__ = (
    "AcceptAccountLinkInvitationRequestTypeDef",
    "AcceptAccountLinkInvitationResultTypeDef",
    "AccessEndpointConfigOutputTypeDef",
    "AccessEndpointConfigTypeDef",
    "AccessEndpointTypeDef",
    "AccountLinkTypeDef",
    "AccountModelTypeDef",
    "AccountModificationTypeDef",
    "ActiveDirectoryConfigTypeDef",
    "AgentEnforcedPolicyAssociationTypeDef",
    "AgentEnforcedPolicyErrorTypeDef",
    "AgentEnforcedPolicyListSummaryTypeDef",
    "AgentEnforcedPolicySummaryTypeDef",
    "AgentEnforcedPolicyTypeDef",
    "AgentRuntimeErrorTypeDef",
    "AgentRuntimeTypeDef",
    "AgenticAccountSetupTypeDef",
    "AgenticConnectorErrorTypeDef",
    "AgenticConnectorOAuthConfigTypeDef",
    "AgenticConnectorSummaryTypeDef",
    "AgenticConnectorTypeDef",
    "AgenticContextErrorTypeDef",
    "AgenticContextMetadataTypeDef",
    "AgenticContextSummaryTypeDef",
    "AgenticContextTypeDef",
    "AgenticPersonaConfigurationErrorTypeDef",
    "AgenticPersonaConfigurationSummaryTypeDef",
    "AgenticPersonaConfigurationTypeDef",
    "AgenticRuntimeStateTypeDef",
    "AgenticWorkspaceConfigurationTypeDef",
    "ApplicationResourceAssociationTypeDef",
    "ApplicationSettingsRequestTypeDef",
    "ApplicationSettingsResponseTypeDef",
    "AssociateAccountModelsRequestTypeDef",
    "AssociateAgentEnforcedPolicyRequestTypeDef",
    "AssociateConnectionAliasRequestTypeDef",
    "AssociateConnectionAliasResultTypeDef",
    "AssociateIpGroupsRequestTypeDef",
    "AssociateWorkspaceAgenticConnectorsRequestTypeDef",
    "AssociateWorkspaceAgenticContextsRequestTypeDef",
    "AssociateWorkspaceApplicationRequestTypeDef",
    "AssociateWorkspaceApplicationResultTypeDef",
    "AssociateWorkspaceEnforcedPolicyRequestTypeDef",
    "AssociateWorkspaceModelsRequestTypeDef",
    "AssociationStateReasonTypeDef",
    "AuthorizeIpRulesRequestTypeDef",
    "BatchGetAgentEnforcedPolicyRequestTypeDef",
    "BatchGetAgentEnforcedPolicyResultTypeDef",
    "BatchGetAgentRuntimeRequestTypeDef",
    "BatchGetAgentRuntimeResultTypeDef",
    "BatchGetAgenticConnectorRequestTypeDef",
    "BatchGetAgenticConnectorResultTypeDef",
    "BatchGetAgenticContextMetadataRequestTypeDef",
    "BatchGetAgenticContextMetadataResultTypeDef",
    "BatchGetAgenticPersonaConfigurationRequestTypeDef",
    "BatchGetAgenticPersonaConfigurationResultTypeDef",
    "BatchGetModelRequestTypeDef",
    "BatchGetModelResultTypeDef",
    "BatchGetWorkspaceEnforcedPolicyRequestTypeDef",
    "BatchGetWorkspaceEnforcedPolicyResultTypeDef",
    "BlobTypeDef",
    "BundleResourceAssociationTypeDef",
    "CapacityStatusTypeDef",
    "CapacityTypeDef",
    "CertificateBasedAuthPropertiesTypeDef",
    "ClientPropertiesResultTypeDef",
    "ClientPropertiesTypeDef",
    "ComputeTypeTypeDef",
    "ConnectClientAddInTypeDef",
    "ConnectionAliasAssociationTypeDef",
    "ConnectionAliasPermissionTypeDef",
    "ConnectionAliasTypeDef",
    "CopyWorkspaceImageRequestTypeDef",
    "CopyWorkspaceImageResultTypeDef",
    "CreateAccountLinkInvitationRequestTypeDef",
    "CreateAccountLinkInvitationResultTypeDef",
    "CreateAgentEnforcedPolicyRequestTypeDef",
    "CreateAgentEnforcedPolicyResultTypeDef",
    "CreateAgenticContextRequestTypeDef",
    "CreateAgenticContextResultTypeDef",
    "CreateAgenticPersonaConfigurationRequestTypeDef",
    "CreateAgenticPersonaConfigurationResultTypeDef",
    "CreateConnectClientAddInRequestTypeDef",
    "CreateConnectClientAddInResultTypeDef",
    "CreateConnectionAliasRequestTypeDef",
    "CreateConnectionAliasResultTypeDef",
    "CreateIpGroupRequestTypeDef",
    "CreateIpGroupResultTypeDef",
    "CreateStandbyWorkspacesRequestTypeDef",
    "CreateStandbyWorkspacesResultTypeDef",
    "CreateTagsRequestTypeDef",
    "CreateUpdatedWorkspaceImageRequestTypeDef",
    "CreateUpdatedWorkspaceImageResultTypeDef",
    "CreateWorkspaceBundleRequestTypeDef",
    "CreateWorkspaceBundleResultTypeDef",
    "CreateWorkspaceEnforcedPolicyRequestTypeDef",
    "CreateWorkspaceEnforcedPolicyResultTypeDef",
    "CreateWorkspaceImageRequestTypeDef",
    "CreateWorkspaceImageResultTypeDef",
    "CreateWorkspacesPoolRequestTypeDef",
    "CreateWorkspacesPoolResultTypeDef",
    "CreateWorkspacesRequestTypeDef",
    "CreateWorkspacesResultTypeDef",
    "CustomWorkspaceImageImportErrorDetailsTypeDef",
    "DataReplicationSettingsTypeDef",
    "DefaultClientBrandingAttributesTypeDef",
    "DefaultImportClientBrandingAttributesTypeDef",
    "DefaultWorkspaceCreationPropertiesTypeDef",
    "DeleteAccountLinkInvitationRequestTypeDef",
    "DeleteAccountLinkInvitationResultTypeDef",
    "DeleteAgentEnforcedPolicyRequestTypeDef",
    "DeleteAgenticContextRequestTypeDef",
    "DeleteAgenticPersonaConfigurationRequestTypeDef",
    "DeleteClientBrandingRequestTypeDef",
    "DeleteConnectClientAddInRequestTypeDef",
    "DeleteConnectionAliasRequestTypeDef",
    "DeleteIpGroupRequestTypeDef",
    "DeleteTagsRequestTypeDef",
    "DeleteWorkspaceBundleRequestTypeDef",
    "DeleteWorkspaceEnforcedPolicyRequestTypeDef",
    "DeleteWorkspaceImageRequestTypeDef",
    "DeployWorkspaceApplicationsRequestTypeDef",
    "DeployWorkspaceApplicationsResultTypeDef",
    "DeregisterWorkspaceDirectoryRequestTypeDef",
    "DescribeAccountModificationsRequestPaginateTypeDef",
    "DescribeAccountModificationsRequestTypeDef",
    "DescribeAccountModificationsResultTypeDef",
    "DescribeAccountResultTypeDef",
    "DescribeApplicationAssociationsRequestTypeDef",
    "DescribeApplicationAssociationsResultTypeDef",
    "DescribeApplicationsRequestTypeDef",
    "DescribeApplicationsResultTypeDef",
    "DescribeBundleAssociationsRequestTypeDef",
    "DescribeBundleAssociationsResultTypeDef",
    "DescribeClientBrandingRequestTypeDef",
    "DescribeClientBrandingResultTypeDef",
    "DescribeClientPropertiesRequestTypeDef",
    "DescribeClientPropertiesResultTypeDef",
    "DescribeConnectClientAddInsRequestTypeDef",
    "DescribeConnectClientAddInsResultTypeDef",
    "DescribeConnectionAliasPermissionsRequestTypeDef",
    "DescribeConnectionAliasPermissionsResultTypeDef",
    "DescribeConnectionAliasesRequestTypeDef",
    "DescribeConnectionAliasesResultTypeDef",
    "DescribeCustomWorkspaceImageImportRequestTypeDef",
    "DescribeCustomWorkspaceImageImportResultTypeDef",
    "DescribeImageAssociationsRequestTypeDef",
    "DescribeImageAssociationsResultTypeDef",
    "DescribeIpGroupsRequestPaginateTypeDef",
    "DescribeIpGroupsRequestTypeDef",
    "DescribeIpGroupsResultTypeDef",
    "DescribeTagsRequestTypeDef",
    "DescribeTagsResultTypeDef",
    "DescribeWorkspaceAssociationsRequestTypeDef",
    "DescribeWorkspaceAssociationsResultTypeDef",
    "DescribeWorkspaceBundlesRequestPaginateTypeDef",
    "DescribeWorkspaceBundlesRequestTypeDef",
    "DescribeWorkspaceBundlesResultTypeDef",
    "DescribeWorkspaceDirectoriesFilterTypeDef",
    "DescribeWorkspaceDirectoriesRequestPaginateTypeDef",
    "DescribeWorkspaceDirectoriesRequestTypeDef",
    "DescribeWorkspaceDirectoriesResultTypeDef",
    "DescribeWorkspaceImagePermissionsRequestTypeDef",
    "DescribeWorkspaceImagePermissionsResultTypeDef",
    "DescribeWorkspaceImagesRequestPaginateTypeDef",
    "DescribeWorkspaceImagesRequestTypeDef",
    "DescribeWorkspaceImagesResultTypeDef",
    "DescribeWorkspaceSnapshotsRequestTypeDef",
    "DescribeWorkspaceSnapshotsResultTypeDef",
    "DescribeWorkspacesConnectionStatusRequestPaginateTypeDef",
    "DescribeWorkspacesConnectionStatusRequestTypeDef",
    "DescribeWorkspacesConnectionStatusResultTypeDef",
    "DescribeWorkspacesPoolSessionsRequestTypeDef",
    "DescribeWorkspacesPoolSessionsResultTypeDef",
    "DescribeWorkspacesPoolsFilterTypeDef",
    "DescribeWorkspacesPoolsRequestTypeDef",
    "DescribeWorkspacesPoolsResultTypeDef",
    "DescribeWorkspacesRequestPaginateTypeDef",
    "DescribeWorkspacesRequestTypeDef",
    "DescribeWorkspacesResultTypeDef",
    "DisassociateAccountModelsRequestTypeDef",
    "DisassociateConnectionAliasRequestTypeDef",
    "DisassociateIpGroupsRequestTypeDef",
    "DisassociateWorkspaceAgenticConnectorsRequestTypeDef",
    "DisassociateWorkspaceAgenticContextsRequestTypeDef",
    "DisassociateWorkspaceApplicationRequestTypeDef",
    "DisassociateWorkspaceApplicationResultTypeDef",
    "DisassociateWorkspaceModelsRequestTypeDef",
    "ErrorDetailsTypeDef",
    "FailedCreateStandbyWorkspacesRequestTypeDef",
    "FailedCreateWorkspaceRequestTypeDef",
    "FailedWorkspaceChangeRequestTypeDef",
    "GetAccountLinkRequestTypeDef",
    "GetAccountLinkResultTypeDef",
    "GetAgenticAccountSetupResultTypeDef",
    "GetAgenticContextRequestTypeDef",
    "GetAgenticContextResultTypeDef",
    "GetAgenticWorkspaceConfigurationRequestTypeDef",
    "GetAgenticWorkspaceConfigurationResultTypeDef",
    "GlobalAcceleratorForDirectoryTypeDef",
    "GlobalAcceleratorForWorkSpaceTypeDef",
    "IDCConfigTypeDef",
    "IamPropertiesTypeDef",
    "ImagePermissionTypeDef",
    "ImageResourceAssociationTypeDef",
    "ImageSourceIdentifierTypeDef",
    "ImportClientBrandingRequestTypeDef",
    "ImportClientBrandingResultTypeDef",
    "ImportCustomWorkspaceImageRequestTypeDef",
    "ImportCustomWorkspaceImageResultTypeDef",
    "ImportWorkspaceImageRequestTypeDef",
    "ImportWorkspaceImageResultTypeDef",
    "InstalledApplicationsDifferenceTypeDef",
    "IosClientBrandingAttributesTypeDef",
    "IosImportClientBrandingAttributesTypeDef",
    "IpRuleItemTypeDef",
    "ListAccountLinksRequestPaginateTypeDef",
    "ListAccountLinksRequestTypeDef",
    "ListAccountLinksResultTypeDef",
    "ListAccountModelsRequestPaginateTypeDef",
    "ListAccountModelsRequestTypeDef",
    "ListAccountModelsResultTypeDef",
    "ListAgentEnforcedPoliciesRequestPaginateTypeDef",
    "ListAgentEnforcedPoliciesRequestTypeDef",
    "ListAgentEnforcedPoliciesResultTypeDef",
    "ListAgenticConnectorsRequestPaginateTypeDef",
    "ListAgenticConnectorsRequestTypeDef",
    "ListAgenticConnectorsResultTypeDef",
    "ListAgenticContextsRequestPaginateTypeDef",
    "ListAgenticContextsRequestTypeDef",
    "ListAgenticContextsResultTypeDef",
    "ListAgenticPersonaConfigurationsRequestPaginateTypeDef",
    "ListAgenticPersonaConfigurationsRequestTypeDef",
    "ListAgenticPersonaConfigurationsResultTypeDef",
    "ListAvailableManagementCidrRangesRequestPaginateTypeDef",
    "ListAvailableManagementCidrRangesRequestTypeDef",
    "ListAvailableManagementCidrRangesResultTypeDef",
    "ListSupportedModelsRequestPaginateTypeDef",
    "ListSupportedModelsRequestTypeDef",
    "ListSupportedModelsResultTypeDef",
    "ListWorkspaceEnforcedPoliciesRequestPaginateTypeDef",
    "ListWorkspaceEnforcedPoliciesRequestTypeDef",
    "ListWorkspaceEnforcedPoliciesResultTypeDef",
    "MicrosoftEntraConfigTypeDef",
    "MigrateWorkspaceRequestTypeDef",
    "MigrateWorkspaceResultTypeDef",
    "ModelErrorTypeDef",
    "ModelSummaryTypeDef",
    "ModelTypeDef",
    "ModificationStateTypeDef",
    "ModifyAccountRequestTypeDef",
    "ModifyAccountResultTypeDef",
    "ModifyCertificateBasedAuthPropertiesRequestTypeDef",
    "ModifyClientPropertiesRequestTypeDef",
    "ModifyEndpointEncryptionModeRequestTypeDef",
    "ModifySamlPropertiesRequestTypeDef",
    "ModifySelfservicePermissionsRequestTypeDef",
    "ModifyStreamingPropertiesRequestTypeDef",
    "ModifyWorkspaceAccessPropertiesRequestTypeDef",
    "ModifyWorkspaceCreationPropertiesRequestTypeDef",
    "ModifyWorkspaceIamPropertiesRequestTypeDef",
    "ModifyWorkspacePropertiesRequestTypeDef",
    "ModifyWorkspaceStateRequestTypeDef",
    "NetworkAccessConfigurationTypeDef",
    "OperatingSystemTypeDef",
    "PaginatorConfigTypeDef",
    "PendingCreateStandbyWorkspacesRequestTypeDef",
    "RebootRequestTypeDef",
    "RebootWorkspacesRequestTypeDef",
    "RebootWorkspacesResultTypeDef",
    "RebuildRequestTypeDef",
    "RebuildWorkspacesRequestTypeDef",
    "RebuildWorkspacesResultTypeDef",
    "RegisterWorkspaceDirectoryRequestTypeDef",
    "RegisterWorkspaceDirectoryResultTypeDef",
    "RejectAccountLinkInvitationRequestTypeDef",
    "RejectAccountLinkInvitationResultTypeDef",
    "RelatedWorkspacePropertiesTypeDef",
    "ResponseMetadataTypeDef",
    "RestoreWorkspaceRequestTypeDef",
    "RevokeIpRulesRequestTypeDef",
    "RootStorageTypeDef",
    "SamlPropertiesTypeDef",
    "SelfservicePermissionsTypeDef",
    "SnapshotPropertiesTypeDef",
    "SnapshotPropertyDifferenceDetailsTypeDef",
    "SnapshotPropertyDifferenceTypeDef",
    "SnapshotTypeDef",
    "StandbyWorkspaceOutputTypeDef",
    "StandbyWorkspaceTypeDef",
    "StandbyWorkspaceUnionTypeDef",
    "StandbyWorkspacesPropertiesTypeDef",
    "StartAgenticAccountSetupRequestTypeDef",
    "StartAgenticAccountSetupResultTypeDef",
    "StartRequestTypeDef",
    "StartWorkspacesPoolRequestTypeDef",
    "StartWorkspacesRequestTypeDef",
    "StartWorkspacesResultTypeDef",
    "StopRequestTypeDef",
    "StopWorkspacesPoolRequestTypeDef",
    "StopWorkspacesRequestTypeDef",
    "StopWorkspacesResultTypeDef",
    "StorageConnectorTypeDef",
    "StreamingPropertiesOutputTypeDef",
    "StreamingPropertiesTypeDef",
    "StreamingPropertiesUnionTypeDef",
    "TagTypeDef",
    "TerminateRequestTypeDef",
    "TerminateWorkspacesPoolRequestTypeDef",
    "TerminateWorkspacesPoolSessionRequestTypeDef",
    "TerminateWorkspacesRequestTypeDef",
    "TerminateWorkspacesResultTypeDef",
    "TimeoutSettingsTypeDef",
    "TimestampTypeDef",
    "UpdateAgenticConnectorActivationStatusRequestTypeDef",
    "UpdateAgenticConnectorActivationStatusResultTypeDef",
    "UpdateConnectClientAddInRequestTypeDef",
    "UpdateConnectionAliasPermissionRequestTypeDef",
    "UpdateResultTypeDef",
    "UpdateRulesOfIpGroupRequestTypeDef",
    "UpdateWorkspaceBundleRequestTypeDef",
    "UpdateWorkspaceImagePermissionRequestTypeDef",
    "UpdateWorkspacesPoolRequestTypeDef",
    "UpdateWorkspacesPoolResultTypeDef",
    "UserSettingTypeDef",
    "UserStorageTypeDef",
    "WorkSpaceApplicationDeploymentTypeDef",
    "WorkSpaceApplicationSummaryTypeDef",
    "WorkSpaceApplicationTypeDef",
    "WorkspaceAccessPropertiesOutputTypeDef",
    "WorkspaceAccessPropertiesTypeDef",
    "WorkspaceAccessPropertiesUnionTypeDef",
    "WorkspaceAgentRuntimeTypeDef",
    "WorkspaceAgenticConnectorTypeDef",
    "WorkspaceAgenticContextTypeDef",
    "WorkspaceBundleTypeDef",
    "WorkspaceConnectionStatusTypeDef",
    "WorkspaceCreationPropertiesTypeDef",
    "WorkspaceDirectoryTypeDef",
    "WorkspaceEnforcedPolicyAssociationTypeDef",
    "WorkspaceEnforcedPolicyErrorTypeDef",
    "WorkspaceEnforcedPolicyListSummaryTypeDef",
    "WorkspaceEnforcedPolicySummaryTypeDef",
    "WorkspaceEnforcedPolicyTypeDef",
    "WorkspaceImageTypeDef",
    "WorkspaceModelTypeDef",
    "WorkspacePropertiesOutputTypeDef",
    "WorkspacePropertiesTypeDef",
    "WorkspacePropertiesUnionTypeDef",
    "WorkspaceRequestOutputTypeDef",
    "WorkspaceRequestTypeDef",
    "WorkspaceRequestUnionTypeDef",
    "WorkspaceResourceAssociationTypeDef",
    "WorkspaceTypeDef",
    "WorkspacesIpGroupTypeDef",
    "WorkspacesPoolErrorTypeDef",
    "WorkspacesPoolSessionTypeDef",
    "WorkspacesPoolTypeDef",
)


class AcceptAccountLinkInvitationRequestTypeDef(TypedDict):
    LinkId: str
    ClientToken: NotRequired[str]


class AccountLinkTypeDef(TypedDict):
    AccountLinkId: NotRequired[str]
    AccountLinkStatus: NotRequired[AccountLinkStatusEnumType]
    SourceAccountId: NotRequired[str]
    TargetAccountId: NotRequired[str]


class ResponseMetadataTypeDef(TypedDict):
    RequestId: str
    HTTPStatusCode: int
    HTTPHeaders: dict[str, str]
    RetryAttempts: int
    HostId: NotRequired[str]


class AccessEndpointTypeDef(TypedDict):
    AccessEndpointType: NotRequired[Literal["STREAMING_WSP"]]
    VpcEndpointId: NotRequired[str]


class AccountModelTypeDef(TypedDict):
    ModelId: str
    Status: Literal["ASSOCIATED"]
    Name: NotRequired[str]


class AccountModificationTypeDef(TypedDict):
    ModificationState: NotRequired[DedicatedTenancyModificationStateEnumType]
    DedicatedTenancySupport: NotRequired[DedicatedTenancySupportResultEnumType]
    DedicatedTenancyManagementCidrRange: NotRequired[str]
    StartTime: NotRequired[datetime]
    ErrorCode: NotRequired[str]
    ErrorMessage: NotRequired[str]


class ActiveDirectoryConfigTypeDef(TypedDict):
    DomainName: str
    ServiceAccountSecretArn: str


class AgentEnforcedPolicyAssociationTypeDef(TypedDict):
    PolicyId: str
    SyncStatus: NotRequired[EnforcedPolicySyncStatusType]
    ErrorCode: NotRequired[Literal["POLICY_APPLY_FAILED"]]
    ErrorMessage: NotRequired[str]


class AgentEnforcedPolicyErrorTypeDef(TypedDict):
    PolicyId: str
    ErrorCode: Literal["NOT_FOUND"]
    Message: str


class AgentEnforcedPolicyListSummaryTypeDef(TypedDict):
    Id: str
    Name: str
    Owner: ResourceOwnerTypeType


class AgentEnforcedPolicySummaryTypeDef(TypedDict):
    Id: str
    Name: str
    CreatedAt: datetime
    Owner: ResourceOwnerTypeType


class AgentEnforcedPolicyTypeDef(TypedDict):
    Id: str
    Name: str
    PolicyBody: str
    CreatedAt: datetime
    Owner: ResourceOwnerTypeType


class AgentRuntimeErrorTypeDef(TypedDict):
    AgentRuntimeId: str
    ErrorCode: Literal["NOT_FOUND"]
    Message: str


class AgentRuntimeTypeDef(TypedDict):
    Id: str
    Name: str


class AgenticAccountSetupTypeDef(TypedDict):
    Status: AgenticAccountSetupStatusType
    ErrorCode: NotRequired[AgenticAccountSetupErrorCodeType]
    ErrorMessage: NotRequired[str]


class AgenticConnectorErrorTypeDef(TypedDict):
    AgenticConnectorId: str
    ErrorCode: Literal["NOT_FOUND"]
    Message: str


class AgenticConnectorOAuthConfigTypeDef(TypedDict):
    ClientId: NotRequired[str]
    ClientSecretArn: NotRequired[str]
    Scopes: NotRequired[list[str]]
    AuthorizationUrl: NotRequired[str]
    TokenUrl: NotRequired[str]


class AgenticConnectorSummaryTypeDef(TypedDict):
    Id: str
    Name: str
    ServerType: AgenticConnectorServerTypeType
    AuthType: AgenticConnectorAuthTypeType
    ActivationStatus: AgenticConnectorActivationStatusType
    Description: NotRequired[str]


class AgenticContextErrorTypeDef(TypedDict):
    AgenticContextId: str
    ErrorCode: Literal["NOT_FOUND"]
    Message: str


class AgenticContextMetadataTypeDef(TypedDict):
    Id: str
    Name: str
    ContextType: AgenticContextTypeType
    TargetFilePath: str
    CreatedAt: datetime
    UpdatedAt: datetime
    Description: NotRequired[str]
    ContextBodySizeBytes: NotRequired[int]


class AgenticContextSummaryTypeDef(TypedDict):
    Id: str
    Name: str
    ContextType: AgenticContextTypeType
    Description: NotRequired[str]


class AgenticContextTypeDef(TypedDict):
    Id: str
    Name: str
    ContextType: AgenticContextTypeType
    TargetFilePath: str
    CreatedAt: datetime
    UpdatedAt: datetime
    Description: NotRequired[str]
    ContextBody: NotRequired[str]
    ContextBodySizeBytes: NotRequired[int]


class AgenticPersonaConfigurationErrorTypeDef(TypedDict):
    AgenticPersonaConfigurationId: str
    ErrorCode: Literal["NOT_FOUND"]
    Message: str


class AgenticPersonaConfigurationSummaryTypeDef(TypedDict):
    Id: str
    Name: str
    Description: NotRequired[str]
    AgenticManagementMode: NotRequired[AgenticManagementModeType]


class AgenticPersonaConfigurationTypeDef(TypedDict):
    Id: str
    Name: str
    AgentRuntimeId: str
    ModelIds: list[str]
    CreatedAt: datetime
    Description: NotRequired[str]
    AgenticConnectorIds: NotRequired[list[str]]
    AgenticContextIds: NotRequired[list[str]]
    WorkspaceEnforcedPolicyId: NotRequired[str]
    AgentEnforcedPolicyId: NotRequired[str]
    AgenticManagementMode: NotRequired[AgenticManagementModeType]


class AgenticRuntimeStateTypeDef(TypedDict):
    Status: AgenticRuntimeStatusType
    ErrorCode: NotRequired[AgenticRuntimeErrorCodeType]
    ErrorMessage: NotRequired[str]


class WorkspaceAgentRuntimeTypeDef(TypedDict):
    Id: str
    Name: str


class WorkspaceAgenticConnectorTypeDef(TypedDict):
    Id: str
    Name: str


class WorkspaceAgenticContextTypeDef(TypedDict):
    Id: str
    Name: str
    ContextType: AgenticContextTypeType
    FileName: str


class WorkspaceEnforcedPolicyAssociationTypeDef(TypedDict):
    PolicyId: str
    SyncStatus: NotRequired[EnforcedPolicySyncStatusType]
    ErrorCode: NotRequired[Literal["POLICY_APPLY_FAILED"]]
    ErrorMessage: NotRequired[str]


class WorkspaceModelTypeDef(TypedDict):
    Id: str
    Name: str


class AssociationStateReasonTypeDef(TypedDict):
    ErrorCode: NotRequired[AssociationErrorCodeType]
    ErrorMessage: NotRequired[str]


class ApplicationSettingsRequestTypeDef(TypedDict):
    Status: ApplicationSettingsStatusEnumType
    SettingsGroup: NotRequired[str]


class ApplicationSettingsResponseTypeDef(TypedDict):
    Status: ApplicationSettingsStatusEnumType
    SettingsGroup: NotRequired[str]
    S3BucketName: NotRequired[str]


class AssociateAccountModelsRequestTypeDef(TypedDict):
    ModelIds: Sequence[str]


class AssociateAgentEnforcedPolicyRequestTypeDef(TypedDict):
    WorkspaceId: str
    PolicyId: str


class AssociateConnectionAliasRequestTypeDef(TypedDict):
    AliasId: str
    ResourceId: str


class AssociateIpGroupsRequestTypeDef(TypedDict):
    DirectoryId: str
    GroupIds: Sequence[str]


class AssociateWorkspaceAgenticConnectorsRequestTypeDef(TypedDict):
    WorkspaceId: str
    AgenticConnectorIds: Sequence[str]


class AssociateWorkspaceAgenticContextsRequestTypeDef(TypedDict):
    WorkspaceId: str
    AgenticContextIds: Sequence[str]


class AssociateWorkspaceApplicationRequestTypeDef(TypedDict):
    WorkspaceId: str
    ApplicationId: str


class AssociateWorkspaceEnforcedPolicyRequestTypeDef(TypedDict):
    WorkspaceId: str
    PolicyId: str


class AssociateWorkspaceModelsRequestTypeDef(TypedDict):
    WorkspaceId: str
    ModelIds: Sequence[str]


class IpRuleItemTypeDef(TypedDict):
    ipRule: NotRequired[str]
    ruleDesc: NotRequired[str]


class BatchGetAgentEnforcedPolicyRequestTypeDef(TypedDict):
    PolicyIds: Sequence[str]


class BatchGetAgentRuntimeRequestTypeDef(TypedDict):
    AgentRuntimeIds: Sequence[str]


class BatchGetAgenticConnectorRequestTypeDef(TypedDict):
    AgenticConnectorIds: Sequence[str]


class BatchGetAgenticContextMetadataRequestTypeDef(TypedDict):
    AgenticContextIds: Sequence[str]


class BatchGetAgenticPersonaConfigurationRequestTypeDef(TypedDict):
    AgenticPersonaConfigurationIds: Sequence[str]


class BatchGetModelRequestTypeDef(TypedDict):
    ModelIds: Sequence[str]


class ModelErrorTypeDef(TypedDict):
    ModelId: str
    ErrorCode: Literal["NOT_FOUND"]
    Message: str


class ModelTypeDef(TypedDict):
    ModelId: str
    Name: str


class BatchGetWorkspaceEnforcedPolicyRequestTypeDef(TypedDict):
    PolicyIds: Sequence[str]


class WorkspaceEnforcedPolicyErrorTypeDef(TypedDict):
    PolicyId: str
    ErrorCode: Literal["NOT_FOUND"]
    Message: str


class WorkspaceEnforcedPolicyTypeDef(TypedDict):
    Id: str
    Name: str
    PolicyBody: str
    CreatedAt: datetime
    Owner: ResourceOwnerTypeType


BlobTypeDef = Union[str, bytes, IO[Any], StreamingBody]


class CapacityStatusTypeDef(TypedDict):
    AvailableUserSessions: int
    DesiredUserSessions: int
    ActualUserSessions: int
    ActiveUserSessions: int


class CapacityTypeDef(TypedDict):
    DesiredUserSessions: int


class CertificateBasedAuthPropertiesTypeDef(TypedDict):
    Status: NotRequired[CertificateBasedAuthStatusEnumType]
    CertificateAuthorityArn: NotRequired[str]


class ClientPropertiesTypeDef(TypedDict):
    ReconnectEnabled: NotRequired[ReconnectEnumType]
    LogUploadEnabled: NotRequired[LogUploadEnumType]
    ClientExperiencePolicy: NotRequired[str]


class ComputeTypeTypeDef(TypedDict):
    Name: NotRequired[ComputeType]


class ConnectClientAddInTypeDef(TypedDict):
    AddInId: NotRequired[str]
    ResourceId: NotRequired[str]
    Name: NotRequired[str]
    URL: NotRequired[str]


class ConnectionAliasAssociationTypeDef(TypedDict):
    AssociationStatus: NotRequired[AssociationStatusType]
    AssociatedAccountId: NotRequired[str]
    ResourceId: NotRequired[str]
    ConnectionIdentifier: NotRequired[str]


class ConnectionAliasPermissionTypeDef(TypedDict):
    SharedAccountId: str
    AllowAssociation: bool


class TagTypeDef(TypedDict):
    Key: str
    Value: NotRequired[str]


class CreateAccountLinkInvitationRequestTypeDef(TypedDict):
    TargetAccountId: str
    ClientToken: NotRequired[str]


class CreateConnectClientAddInRequestTypeDef(TypedDict):
    ResourceId: str
    Name: str
    URL: str


class PendingCreateStandbyWorkspacesRequestTypeDef(TypedDict):
    UserName: NotRequired[str]
    DirectoryId: NotRequired[str]
    State: NotRequired[WorkspaceStateType]
    WorkspaceId: NotRequired[str]


class RootStorageTypeDef(TypedDict):
    Capacity: str


class UserStorageTypeDef(TypedDict):
    Capacity: str


class WorkspaceEnforcedPolicySummaryTypeDef(TypedDict):
    Id: str
    Name: str
    CreatedAt: datetime
    Owner: ResourceOwnerTypeType


OperatingSystemTypeDef = TypedDict(
    "OperatingSystemTypeDef",
    {
        "Type": NotRequired[OperatingSystemTypeType],
    },
)


class TimeoutSettingsTypeDef(TypedDict):
    DisconnectTimeoutInSeconds: NotRequired[int]
    IdleDisconnectTimeoutInSeconds: NotRequired[int]
    MaxUserDurationInSeconds: NotRequired[int]


class CustomWorkspaceImageImportErrorDetailsTypeDef(TypedDict):
    ErrorCode: NotRequired[str]
    ErrorMessage: NotRequired[str]


class DataReplicationSettingsTypeDef(TypedDict):
    DataReplication: NotRequired[DataReplicationType]
    RecoverySnapshotTime: NotRequired[datetime]


class DefaultClientBrandingAttributesTypeDef(TypedDict):
    LogoUrl: NotRequired[str]
    SupportEmail: NotRequired[str]
    SupportLink: NotRequired[str]
    ForgotPasswordLink: NotRequired[str]
    LoginMessage: NotRequired[dict[str, str]]


class DefaultWorkspaceCreationPropertiesTypeDef(TypedDict):
    EnableInternetAccess: NotRequired[bool]
    DefaultOu: NotRequired[str]
    CustomSecurityGroupId: NotRequired[str]
    UserEnabledAsLocalAdministrator: NotRequired[bool]
    EnableMaintenanceMode: NotRequired[bool]
    InstanceIamRoleArn: NotRequired[str]


class DeleteAccountLinkInvitationRequestTypeDef(TypedDict):
    LinkId: str
    ClientToken: NotRequired[str]


class DeleteAgentEnforcedPolicyRequestTypeDef(TypedDict):
    PolicyId: str


class DeleteAgenticContextRequestTypeDef(TypedDict):
    AgenticContextId: str


class DeleteAgenticPersonaConfigurationRequestTypeDef(TypedDict):
    AgenticPersonaConfigurationId: str


class DeleteClientBrandingRequestTypeDef(TypedDict):
    ResourceId: str
    Platforms: Sequence[ClientDeviceTypeType]


class DeleteConnectClientAddInRequestTypeDef(TypedDict):
    AddInId: str
    ResourceId: str


class DeleteConnectionAliasRequestTypeDef(TypedDict):
    AliasId: str


class DeleteIpGroupRequestTypeDef(TypedDict):
    GroupId: str


class DeleteTagsRequestTypeDef(TypedDict):
    ResourceId: str
    TagKeys: Sequence[str]


class DeleteWorkspaceBundleRequestTypeDef(TypedDict):
    BundleId: NotRequired[str]


class DeleteWorkspaceEnforcedPolicyRequestTypeDef(TypedDict):
    PolicyId: str


class DeleteWorkspaceImageRequestTypeDef(TypedDict):
    ImageId: str


class DeployWorkspaceApplicationsRequestTypeDef(TypedDict):
    WorkspaceId: str
    Force: NotRequired[bool]


class DeregisterWorkspaceDirectoryRequestTypeDef(TypedDict):
    DirectoryId: str


class PaginatorConfigTypeDef(TypedDict):
    MaxItems: NotRequired[int]
    PageSize: NotRequired[int]
    StartingToken: NotRequired[str]


class DescribeAccountModificationsRequestTypeDef(TypedDict):
    NextToken: NotRequired[str]


class DescribeApplicationAssociationsRequestTypeDef(TypedDict):
    ApplicationId: str
    AssociatedResourceTypes: Sequence[ApplicationAssociatedResourceTypeType]
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class DescribeApplicationsRequestTypeDef(TypedDict):
    ApplicationIds: NotRequired[Sequence[str]]
    ComputeTypeNames: NotRequired[Sequence[ComputeType]]
    LicenseType: NotRequired[WorkSpaceApplicationLicenseTypeType]
    OperatingSystemNames: NotRequired[Sequence[OperatingSystemNameType]]
    Owner: NotRequired[str]
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class WorkSpaceApplicationTypeDef(TypedDict):
    ApplicationId: NotRequired[str]
    Created: NotRequired[datetime]
    Description: NotRequired[str]
    LicenseType: NotRequired[WorkSpaceApplicationLicenseTypeType]
    Name: NotRequired[str]
    Owner: NotRequired[str]
    State: NotRequired[WorkSpaceApplicationStateType]
    SupportedComputeTypeNames: NotRequired[list[ComputeType]]
    SupportedOperatingSystemNames: NotRequired[list[OperatingSystemNameType]]


class DescribeBundleAssociationsRequestTypeDef(TypedDict):
    BundleId: str
    AssociatedResourceTypes: Sequence[Literal["APPLICATION"]]


class DescribeClientBrandingRequestTypeDef(TypedDict):
    ResourceId: str


class IosClientBrandingAttributesTypeDef(TypedDict):
    LogoUrl: NotRequired[str]
    Logo2xUrl: NotRequired[str]
    Logo3xUrl: NotRequired[str]
    SupportEmail: NotRequired[str]
    SupportLink: NotRequired[str]
    ForgotPasswordLink: NotRequired[str]
    LoginMessage: NotRequired[dict[str, str]]


class DescribeClientPropertiesRequestTypeDef(TypedDict):
    ResourceIds: Sequence[str]


class DescribeConnectClientAddInsRequestTypeDef(TypedDict):
    ResourceId: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


class DescribeConnectionAliasPermissionsRequestTypeDef(TypedDict):
    AliasId: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


class DescribeConnectionAliasesRequestTypeDef(TypedDict):
    AliasIds: NotRequired[Sequence[str]]
    ResourceId: NotRequired[str]
    Limit: NotRequired[int]
    NextToken: NotRequired[str]


class DescribeCustomWorkspaceImageImportRequestTypeDef(TypedDict):
    ImageId: str


class ImageSourceIdentifierTypeDef(TypedDict):
    Ec2ImportTaskId: NotRequired[str]
    ImageBuildVersionArn: NotRequired[str]
    Ec2ImageId: NotRequired[str]


class DescribeImageAssociationsRequestTypeDef(TypedDict):
    ImageId: str
    AssociatedResourceTypes: Sequence[Literal["APPLICATION"]]


class DescribeIpGroupsRequestTypeDef(TypedDict):
    GroupIds: NotRequired[Sequence[str]]
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


class DescribeTagsRequestTypeDef(TypedDict):
    ResourceId: str


class DescribeWorkspaceAssociationsRequestTypeDef(TypedDict):
    WorkspaceId: str
    AssociatedResourceTypes: Sequence[Literal["APPLICATION"]]


class DescribeWorkspaceBundlesRequestTypeDef(TypedDict):
    BundleIds: NotRequired[Sequence[str]]
    Owner: NotRequired[str]
    NextToken: NotRequired[str]


class DescribeWorkspaceDirectoriesFilterTypeDef(TypedDict):
    Name: DescribeWorkspaceDirectoriesFilterNameType
    Values: Sequence[str]


class DescribeWorkspaceImagePermissionsRequestTypeDef(TypedDict):
    ImageId: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


class ImagePermissionTypeDef(TypedDict):
    SharedAccountId: NotRequired[str]


class DescribeWorkspaceImagesRequestTypeDef(TypedDict):
    ImageIds: NotRequired[Sequence[str]]
    ImageType: NotRequired[ImageTypeType]
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


class DescribeWorkspaceSnapshotsRequestTypeDef(TypedDict):
    WorkspaceId: str


class DescribeWorkspacesConnectionStatusRequestTypeDef(TypedDict):
    WorkspaceIds: NotRequired[Sequence[str]]
    NextToken: NotRequired[str]


class WorkspaceConnectionStatusTypeDef(TypedDict):
    WorkspaceId: NotRequired[str]
    ConnectionState: NotRequired[ConnectionStateType]
    ConnectionStateCheckTimestamp: NotRequired[datetime]
    LastKnownUserConnectionTimestamp: NotRequired[datetime]


class DescribeWorkspacesPoolSessionsRequestTypeDef(TypedDict):
    PoolId: str
    UserId: NotRequired[str]
    Limit: NotRequired[int]
    NextToken: NotRequired[str]


class DescribeWorkspacesPoolsFilterTypeDef(TypedDict):
    Name: Literal["PoolName"]
    Values: Sequence[str]
    Operator: DescribeWorkspacesPoolsFilterOperatorType


class DescribeWorkspacesRequestTypeDef(TypedDict):
    WorkspaceIds: NotRequired[Sequence[str]]
    DirectoryId: NotRequired[str]
    UserName: NotRequired[str]
    BundleId: NotRequired[str]
    Limit: NotRequired[int]
    NextToken: NotRequired[str]
    WorkspaceName: NotRequired[str]


class DisassociateAccountModelsRequestTypeDef(TypedDict):
    ModelIds: Sequence[str]


class DisassociateConnectionAliasRequestTypeDef(TypedDict):
    AliasId: str


class DisassociateIpGroupsRequestTypeDef(TypedDict):
    DirectoryId: str
    GroupIds: Sequence[str]


class DisassociateWorkspaceAgenticConnectorsRequestTypeDef(TypedDict):
    WorkspaceId: str
    AgenticConnectorIds: Sequence[str]


class DisassociateWorkspaceAgenticContextsRequestTypeDef(TypedDict):
    WorkspaceId: str
    AgenticContextIds: Sequence[str]


class DisassociateWorkspaceApplicationRequestTypeDef(TypedDict):
    WorkspaceId: str
    ApplicationId: str


class DisassociateWorkspaceModelsRequestTypeDef(TypedDict):
    WorkspaceId: str
    ModelIds: Sequence[str]


class ErrorDetailsTypeDef(TypedDict):
    ErrorCode: NotRequired[WorkspaceImageErrorDetailCodeType]
    ErrorMessage: NotRequired[str]


class FailedWorkspaceChangeRequestTypeDef(TypedDict):
    WorkspaceId: NotRequired[str]
    ErrorCode: NotRequired[str]
    ErrorMessage: NotRequired[str]


class GetAccountLinkRequestTypeDef(TypedDict):
    LinkId: NotRequired[str]
    LinkedAccountId: NotRequired[str]


class GetAgenticContextRequestTypeDef(TypedDict):
    AgenticContextId: str


class GetAgenticWorkspaceConfigurationRequestTypeDef(TypedDict):
    WorkspaceId: str


class GlobalAcceleratorForDirectoryTypeDef(TypedDict):
    Mode: AGAModeForDirectoryEnumType
    PreferredProtocol: NotRequired[AGAPreferredProtocolForDirectoryType]


class GlobalAcceleratorForWorkSpaceTypeDef(TypedDict):
    Mode: AGAModeForWorkSpaceEnumType
    PreferredProtocol: NotRequired[AGAPreferredProtocolForWorkSpaceType]


class IDCConfigTypeDef(TypedDict):
    InstanceArn: NotRequired[str]
    ApplicationArn: NotRequired[str]


class IamPropertiesTypeDef(TypedDict):
    WorkspaceIamRoleArn: NotRequired[str]


class WorkSpaceApplicationSummaryTypeDef(TypedDict):
    ApplicationId: str
    DisplayName: NotRequired[str]


class ListAccountLinksRequestTypeDef(TypedDict):
    LinkStatusFilter: NotRequired[Sequence[AccountLinkStatusEnumType]]
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


class ListAccountModelsRequestTypeDef(TypedDict):
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListAgentEnforcedPoliciesRequestTypeDef(TypedDict):
    Owner: NotRequired[ResourceOwnerTypeType]
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListAgenticConnectorsRequestTypeDef(TypedDict):
    ActivationStatus: NotRequired[AgenticConnectorActivationStatusType]
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListAgenticContextsRequestTypeDef(TypedDict):
    ContextType: NotRequired[AgenticContextTypeType]
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListAgenticPersonaConfigurationsRequestTypeDef(TypedDict):
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListAvailableManagementCidrRangesRequestTypeDef(TypedDict):
    ManagementCidrRangeConstraint: str
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListSupportedModelsRequestTypeDef(TypedDict):
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ModelSummaryTypeDef(TypedDict):
    ModelId: str
    Name: str


class ListWorkspaceEnforcedPoliciesRequestTypeDef(TypedDict):
    Owner: NotRequired[ResourceOwnerTypeType]
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class WorkspaceEnforcedPolicyListSummaryTypeDef(TypedDict):
    Id: str
    Name: str
    Owner: ResourceOwnerTypeType


class MicrosoftEntraConfigTypeDef(TypedDict):
    TenantId: NotRequired[str]
    ApplicationConfigSecretArn: NotRequired[str]


class MigrateWorkspaceRequestTypeDef(TypedDict):
    SourceWorkspaceId: str
    BundleId: str


class ModificationStateTypeDef(TypedDict):
    Resource: NotRequired[ModificationResourceEnumType]
    State: NotRequired[ModificationStateEnumType]


class ModifyAccountRequestTypeDef(TypedDict):
    DedicatedTenancySupport: NotRequired[Literal["ENABLED"]]
    DedicatedTenancyManagementCidrRange: NotRequired[str]


class ModifyEndpointEncryptionModeRequestTypeDef(TypedDict):
    DirectoryId: str
    EndpointEncryptionMode: EndpointEncryptionModeType


class SamlPropertiesTypeDef(TypedDict):
    Status: NotRequired[SamlStatusEnumType]
    UserAccessUrl: NotRequired[str]
    RelayStateParameterName: NotRequired[str]


class SelfservicePermissionsTypeDef(TypedDict):
    RestartWorkspace: NotRequired[ReconnectEnumType]
    IncreaseVolumeSize: NotRequired[ReconnectEnumType]
    ChangeComputeType: NotRequired[ReconnectEnumType]
    SwitchRunningMode: NotRequired[ReconnectEnumType]
    RebuildWorkspace: NotRequired[ReconnectEnumType]
    NestedVirtualization: NotRequired[ReconnectEnumType]
    EnableEndUserAdvisor: NotRequired[ReconnectEnumType]


class WorkspaceCreationPropertiesTypeDef(TypedDict):
    EnableInternetAccess: NotRequired[bool]
    DefaultOu: NotRequired[str]
    CustomSecurityGroupId: NotRequired[str]
    UserEnabledAsLocalAdministrator: NotRequired[bool]
    EnableMaintenanceMode: NotRequired[bool]
    InstanceIamRoleArn: NotRequired[str]


class ModifyWorkspaceIamPropertiesRequestTypeDef(TypedDict):
    ResourceId: str
    WorkspaceIamRoleArn: NotRequired[str]
    PropertiesToDelete: NotRequired[Sequence[Literal["WORKSPACE_IAM_ROLE_ARN"]]]


class ModifyWorkspaceStateRequestTypeDef(TypedDict):
    WorkspaceId: str
    WorkspaceState: TargetWorkspaceStateType


class NetworkAccessConfigurationTypeDef(TypedDict):
    EniPrivateIpAddress: NotRequired[str]
    EniId: NotRequired[str]


class RebootRequestTypeDef(TypedDict):
    WorkspaceId: str


TimestampTypeDef = Union[datetime, str]


class RejectAccountLinkInvitationRequestTypeDef(TypedDict):
    LinkId: str
    ClientToken: NotRequired[str]


RelatedWorkspacePropertiesTypeDef = TypedDict(
    "RelatedWorkspacePropertiesTypeDef",
    {
        "WorkspaceId": NotRequired[str],
        "Region": NotRequired[str],
        "State": NotRequired[WorkspaceStateType],
        "Type": NotRequired[StandbyWorkspaceRelationshipTypeType],
    },
)


class RevokeIpRulesRequestTypeDef(TypedDict):
    GroupId: str
    UserRules: Sequence[str]


class StandbyWorkspacesPropertiesTypeDef(TypedDict):
    StandbyWorkspaceId: NotRequired[str]
    DataReplication: NotRequired[DataReplicationType]
    RecoverySnapshotTime: NotRequired[datetime]


class StartAgenticAccountSetupRequestTypeDef(TypedDict):
    ClientToken: NotRequired[str]


class StartRequestTypeDef(TypedDict):
    WorkspaceId: NotRequired[str]


class StartWorkspacesPoolRequestTypeDef(TypedDict):
    PoolId: str


class StopRequestTypeDef(TypedDict):
    WorkspaceId: NotRequired[str]


class StopWorkspacesPoolRequestTypeDef(TypedDict):
    PoolId: str


class StorageConnectorTypeDef(TypedDict):
    ConnectorType: Literal["HOME_FOLDER"]
    Status: StorageConnectorStatusEnumType


class UserSettingTypeDef(TypedDict):
    Action: UserSettingActionEnumType
    Permission: UserSettingPermissionEnumType
    MaximumLength: NotRequired[int]


class TerminateRequestTypeDef(TypedDict):
    WorkspaceId: str


class TerminateWorkspacesPoolRequestTypeDef(TypedDict):
    PoolId: str


class TerminateWorkspacesPoolSessionRequestTypeDef(TypedDict):
    SessionId: str


class UpdateAgenticConnectorActivationStatusRequestTypeDef(TypedDict):
    AgenticConnectorId: str
    ActivationStatus: AgenticConnectorTargetActivationStatusType


class UpdateConnectClientAddInRequestTypeDef(TypedDict):
    AddInId: str
    ResourceId: str
    Name: NotRequired[str]
    URL: NotRequired[str]


class UpdateResultTypeDef(TypedDict):
    UpdateAvailable: NotRequired[bool]
    Description: NotRequired[str]


class UpdateWorkspaceBundleRequestTypeDef(TypedDict):
    BundleId: NotRequired[str]
    ImageId: NotRequired[str]


class UpdateWorkspaceImagePermissionRequestTypeDef(TypedDict):
    ImageId: str
    AllowCopyImage: bool
    SharedAccountId: str


class WorkspacesPoolErrorTypeDef(TypedDict):
    ErrorCode: NotRequired[WorkspacesPoolErrorCodeType]
    ErrorMessage: NotRequired[str]


class AcceptAccountLinkInvitationResultTypeDef(TypedDict):
    AccountLink: AccountLinkTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class AssociateConnectionAliasResultTypeDef(TypedDict):
    ConnectionIdentifier: str
    ResponseMetadata: ResponseMetadataTypeDef


class CopyWorkspaceImageResultTypeDef(TypedDict):
    ImageId: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateAccountLinkInvitationResultTypeDef(TypedDict):
    AccountLink: AccountLinkTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class CreateAgenticContextResultTypeDef(TypedDict):
    AgenticContextId: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateAgenticPersonaConfigurationResultTypeDef(TypedDict):
    AgenticPersonaConfigurationId: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateConnectClientAddInResultTypeDef(TypedDict):
    AddInId: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateConnectionAliasResultTypeDef(TypedDict):
    AliasId: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateIpGroupResultTypeDef(TypedDict):
    GroupId: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateUpdatedWorkspaceImageResultTypeDef(TypedDict):
    ImageId: str
    ResponseMetadata: ResponseMetadataTypeDef


class DeleteAccountLinkInvitationResultTypeDef(TypedDict):
    AccountLink: AccountLinkTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class DescribeAccountResultTypeDef(TypedDict):
    DedicatedTenancySupport: DedicatedTenancySupportResultEnumType
    DedicatedTenancyManagementCidrRange: str
    DedicatedTenancyAccountType: DedicatedTenancyAccountTypeType
    Message: str
    ResponseMetadata: ResponseMetadataTypeDef


class GetAccountLinkResultTypeDef(TypedDict):
    AccountLink: AccountLinkTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ImportCustomWorkspaceImageResultTypeDef(TypedDict):
    ImageId: str
    State: CustomWorkspaceImageImportStateType
    ResponseMetadata: ResponseMetadataTypeDef


class ImportWorkspaceImageResultTypeDef(TypedDict):
    ImageId: str
    ResponseMetadata: ResponseMetadataTypeDef


class ListAccountLinksResultTypeDef(TypedDict):
    AccountLinks: list[AccountLinkTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListAvailableManagementCidrRangesResultTypeDef(TypedDict):
    ManagementCidrRanges: list[str]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class MigrateWorkspaceResultTypeDef(TypedDict):
    SourceWorkspaceId: str
    TargetWorkspaceId: str
    ResponseMetadata: ResponseMetadataTypeDef


class ModifyAccountResultTypeDef(TypedDict):
    Message: str
    ResponseMetadata: ResponseMetadataTypeDef


class RegisterWorkspaceDirectoryResultTypeDef(TypedDict):
    DirectoryId: str
    State: WorkspaceDirectoryStateType
    ResponseMetadata: ResponseMetadataTypeDef


class RejectAccountLinkInvitationResultTypeDef(TypedDict):
    AccountLink: AccountLinkTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class AccessEndpointConfigOutputTypeDef(TypedDict):
    AccessEndpoints: list[AccessEndpointTypeDef]
    InternetFallbackProtocols: NotRequired[list[Literal["PCOIP"]]]


class AccessEndpointConfigTypeDef(TypedDict):
    AccessEndpoints: Sequence[AccessEndpointTypeDef]
    InternetFallbackProtocols: NotRequired[Sequence[Literal["PCOIP"]]]


class ListAccountModelsResultTypeDef(TypedDict):
    Models: list[AccountModelTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class DescribeAccountModificationsResultTypeDef(TypedDict):
    AccountModifications: list[AccountModificationTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListAgentEnforcedPoliciesResultTypeDef(TypedDict):
    PolicySummaries: list[AgentEnforcedPolicyListSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class CreateAgentEnforcedPolicyResultTypeDef(TypedDict):
    PolicySummary: AgentEnforcedPolicySummaryTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class BatchGetAgentEnforcedPolicyResultTypeDef(TypedDict):
    Policies: list[AgentEnforcedPolicyTypeDef]
    Errors: list[AgentEnforcedPolicyErrorTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class BatchGetAgentRuntimeResultTypeDef(TypedDict):
    AgentRuntimes: list[AgentRuntimeTypeDef]
    Errors: list[AgentRuntimeErrorTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class GetAgenticAccountSetupResultTypeDef(TypedDict):
    AgenticAccountSetup: AgenticAccountSetupTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class StartAgenticAccountSetupResultTypeDef(TypedDict):
    AgenticAccountSetup: AgenticAccountSetupTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class AgenticConnectorTypeDef(TypedDict):
    Id: str
    Name: str
    ServerType: AgenticConnectorServerTypeType
    AuthType: AgenticConnectorAuthTypeType
    ActivationStatus: AgenticConnectorActivationStatusType
    Description: NotRequired[str]
    Url: NotRequired[str]
    Command: NotRequired[str]
    Args: NotRequired[list[str]]
    OAuthConfig: NotRequired[AgenticConnectorOAuthConfigTypeDef]
    ApiKeySecretArn: NotRequired[str]
    AllowedTools: NotRequired[list[str]]
    BlockedTools: NotRequired[list[str]]
    CreatedAt: NotRequired[datetime]
    UpdatedAt: NotRequired[datetime]


class ListAgenticConnectorsResultTypeDef(TypedDict):
    AgenticConnectorSummaries: list[AgenticConnectorSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class BatchGetAgenticContextMetadataResultTypeDef(TypedDict):
    AgenticContextMetadata: list[AgenticContextMetadataTypeDef]
    Errors: list[AgenticContextErrorTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class ListAgenticContextsResultTypeDef(TypedDict):
    AgenticContextSummaries: list[AgenticContextSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class GetAgenticContextResultTypeDef(TypedDict):
    AgenticContext: AgenticContextTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ListAgenticPersonaConfigurationsResultTypeDef(TypedDict):
    AgenticPersonaConfigurationSummaries: list[AgenticPersonaConfigurationSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class BatchGetAgenticPersonaConfigurationResultTypeDef(TypedDict):
    AgenticPersonaConfigurations: list[AgenticPersonaConfigurationTypeDef]
    Errors: list[AgenticPersonaConfigurationErrorTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class AgenticWorkspaceConfigurationTypeDef(TypedDict):
    Models: list[WorkspaceModelTypeDef]
    AgentRuntime: WorkspaceAgentRuntimeTypeDef
    Connectors: NotRequired[list[WorkspaceAgenticConnectorTypeDef]]
    Contexts: NotRequired[list[WorkspaceAgenticContextTypeDef]]
    WorkspaceEnforcedPolicy: NotRequired[WorkspaceEnforcedPolicyAssociationTypeDef]
    AgentEnforcedPolicy: NotRequired[AgentEnforcedPolicyAssociationTypeDef]
    AgenticRuntimeState: NotRequired[AgenticRuntimeStateTypeDef]
    AgenticManagementMode: NotRequired[AgenticManagementModeType]


class ApplicationResourceAssociationTypeDef(TypedDict):
    ApplicationId: NotRequired[str]
    AssociatedResourceId: NotRequired[str]
    AssociatedResourceType: NotRequired[ApplicationAssociatedResourceTypeType]
    Created: NotRequired[datetime]
    LastUpdatedTime: NotRequired[datetime]
    State: NotRequired[AssociationStateType]
    StateReason: NotRequired[AssociationStateReasonTypeDef]


class BundleResourceAssociationTypeDef(TypedDict):
    AssociatedResourceId: NotRequired[str]
    AssociatedResourceType: NotRequired[Literal["APPLICATION"]]
    BundleId: NotRequired[str]
    Created: NotRequired[datetime]
    LastUpdatedTime: NotRequired[datetime]
    State: NotRequired[AssociationStateType]
    StateReason: NotRequired[AssociationStateReasonTypeDef]


class ImageResourceAssociationTypeDef(TypedDict):
    AssociatedResourceId: NotRequired[str]
    AssociatedResourceType: NotRequired[Literal["APPLICATION"]]
    Created: NotRequired[datetime]
    LastUpdatedTime: NotRequired[datetime]
    ImageId: NotRequired[str]
    State: NotRequired[AssociationStateType]
    StateReason: NotRequired[AssociationStateReasonTypeDef]


class WorkspaceResourceAssociationTypeDef(TypedDict):
    AssociatedResourceId: NotRequired[str]
    AssociatedResourceType: NotRequired[Literal["APPLICATION"]]
    Created: NotRequired[datetime]
    LastUpdatedTime: NotRequired[datetime]
    State: NotRequired[AssociationStateType]
    StateReason: NotRequired[AssociationStateReasonTypeDef]
    WorkspaceId: NotRequired[str]


class AuthorizeIpRulesRequestTypeDef(TypedDict):
    GroupId: str
    UserRules: Sequence[IpRuleItemTypeDef]


class UpdateRulesOfIpGroupRequestTypeDef(TypedDict):
    GroupId: str
    UserRules: Sequence[IpRuleItemTypeDef]


class WorkspacesIpGroupTypeDef(TypedDict):
    groupId: NotRequired[str]
    groupName: NotRequired[str]
    groupDesc: NotRequired[str]
    userRules: NotRequired[list[IpRuleItemTypeDef]]


class BatchGetModelResultTypeDef(TypedDict):
    Models: list[ModelTypeDef]
    Errors: list[ModelErrorTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class BatchGetWorkspaceEnforcedPolicyResultTypeDef(TypedDict):
    Policies: list[WorkspaceEnforcedPolicyTypeDef]
    Errors: list[WorkspaceEnforcedPolicyErrorTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class DefaultImportClientBrandingAttributesTypeDef(TypedDict):
    Logo: NotRequired[BlobTypeDef]
    SupportEmail: NotRequired[str]
    SupportLink: NotRequired[str]
    ForgotPasswordLink: NotRequired[str]
    LoginMessage: NotRequired[Mapping[str, str]]


class IosImportClientBrandingAttributesTypeDef(TypedDict):
    Logo: NotRequired[BlobTypeDef]
    Logo2x: NotRequired[BlobTypeDef]
    Logo3x: NotRequired[BlobTypeDef]
    SupportEmail: NotRequired[str]
    SupportLink: NotRequired[str]
    ForgotPasswordLink: NotRequired[str]
    LoginMessage: NotRequired[Mapping[str, str]]


class ModifyCertificateBasedAuthPropertiesRequestTypeDef(TypedDict):
    ResourceId: str
    CertificateBasedAuthProperties: NotRequired[CertificateBasedAuthPropertiesTypeDef]
    PropertiesToDelete: NotRequired[
        Sequence[Literal["CERTIFICATE_BASED_AUTH_PROPERTIES_CERTIFICATE_AUTHORITY_ARN"]]
    ]


class ClientPropertiesResultTypeDef(TypedDict):
    ResourceId: NotRequired[str]
    ClientProperties: NotRequired[ClientPropertiesTypeDef]


class ModifyClientPropertiesRequestTypeDef(TypedDict):
    ResourceId: str
    ClientProperties: ClientPropertiesTypeDef


class DescribeConnectClientAddInsResultTypeDef(TypedDict):
    AddIns: list[ConnectClientAddInTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ConnectionAliasTypeDef(TypedDict):
    ConnectionString: NotRequired[str]
    AliasId: NotRequired[str]
    State: NotRequired[ConnectionAliasStateType]
    OwnerAccountId: NotRequired[str]
    Associations: NotRequired[list[ConnectionAliasAssociationTypeDef]]


class DescribeConnectionAliasPermissionsResultTypeDef(TypedDict):
    AliasId: str
    ConnectionAliasPermissions: list[ConnectionAliasPermissionTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class UpdateConnectionAliasPermissionRequestTypeDef(TypedDict):
    AliasId: str
    ConnectionAliasPermission: ConnectionAliasPermissionTypeDef


class CopyWorkspaceImageRequestTypeDef(TypedDict):
    Name: str
    SourceImageId: str
    SourceRegion: str
    Description: NotRequired[str]
    Tags: NotRequired[Sequence[TagTypeDef]]


class CreateAgentEnforcedPolicyRequestTypeDef(TypedDict):
    Name: str
    PolicyBody: str
    ClientToken: NotRequired[str]
    Tags: NotRequired[Sequence[TagTypeDef]]


class CreateAgenticContextRequestTypeDef(TypedDict):
    Name: str
    ContextType: AgenticContextTypeType
    TargetFilePath: str
    ClientToken: NotRequired[str]
    Description: NotRequired[str]
    ContextBody: NotRequired[str]
    Tags: NotRequired[Sequence[TagTypeDef]]


class CreateAgenticPersonaConfigurationRequestTypeDef(TypedDict):
    Name: str
    ModelIds: Sequence[str]
    ClientToken: NotRequired[str]
    Description: NotRequired[str]
    AgenticConnectorIds: NotRequired[Sequence[str]]
    AgenticContextIds: NotRequired[Sequence[str]]
    WorkspaceEnforcedPolicyId: NotRequired[str]
    AgentEnforcedPolicyId: NotRequired[str]
    AgenticManagementMode: NotRequired[AgenticManagementModeType]
    Tags: NotRequired[Sequence[TagTypeDef]]


class CreateConnectionAliasRequestTypeDef(TypedDict):
    ConnectionString: str
    Tags: NotRequired[Sequence[TagTypeDef]]


class CreateIpGroupRequestTypeDef(TypedDict):
    GroupName: str
    GroupDesc: NotRequired[str]
    UserRules: NotRequired[Sequence[IpRuleItemTypeDef]]
    Tags: NotRequired[Sequence[TagTypeDef]]


class CreateTagsRequestTypeDef(TypedDict):
    ResourceId: str
    Tags: Sequence[TagTypeDef]


class CreateUpdatedWorkspaceImageRequestTypeDef(TypedDict):
    Name: str
    Description: str
    SourceImageId: str
    Tags: NotRequired[Sequence[TagTypeDef]]


class CreateWorkspaceEnforcedPolicyRequestTypeDef(TypedDict):
    Name: str
    PolicyBody: str
    ClientToken: NotRequired[str]
    Tags: NotRequired[Sequence[TagTypeDef]]


class CreateWorkspaceImageRequestTypeDef(TypedDict):
    Name: str
    Description: str
    WorkspaceId: str
    Tags: NotRequired[Sequence[TagTypeDef]]


class DescribeTagsResultTypeDef(TypedDict):
    TagList: list[TagTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class ImportWorkspaceImageRequestTypeDef(TypedDict):
    Ec2ImageId: str
    IngestionProcess: WorkspaceImageIngestionProcessType
    ImageName: str
    ImageDescription: str
    Tags: NotRequired[Sequence[TagTypeDef]]
    Applications: NotRequired[Sequence[ApplicationType]]


class StandbyWorkspaceOutputTypeDef(TypedDict):
    PrimaryWorkspaceId: str
    DirectoryId: str
    VolumeEncryptionKey: NotRequired[str]
    Tags: NotRequired[list[TagTypeDef]]
    DataReplication: NotRequired[DataReplicationType]


class StandbyWorkspaceTypeDef(TypedDict):
    PrimaryWorkspaceId: str
    DirectoryId: str
    VolumeEncryptionKey: NotRequired[str]
    Tags: NotRequired[Sequence[TagTypeDef]]
    DataReplication: NotRequired[DataReplicationType]


CreateWorkspaceBundleRequestTypeDef = TypedDict(
    "CreateWorkspaceBundleRequestTypeDef",
    {
        "BundleName": str,
        "BundleDescription": str,
        "ImageId": str,
        "ComputeType": ComputeTypeTypeDef,
        "UserStorage": UserStorageTypeDef,
        "RootStorage": NotRequired[RootStorageTypeDef],
        "Tags": NotRequired[Sequence[TagTypeDef]],
    },
)
WorkspaceBundleTypeDef = TypedDict(
    "WorkspaceBundleTypeDef",
    {
        "BundleId": NotRequired[str],
        "Name": NotRequired[str],
        "Owner": NotRequired[str],
        "Description": NotRequired[str],
        "ImageId": NotRequired[str],
        "RootStorage": NotRequired[RootStorageTypeDef],
        "UserStorage": NotRequired[UserStorageTypeDef],
        "ComputeType": NotRequired[ComputeTypeTypeDef],
        "LastUpdatedTime": NotRequired[datetime],
        "CreationTime": NotRequired[datetime],
        "State": NotRequired[WorkspaceBundleStateType],
        "BundleType": NotRequired[BundleTypeType],
    },
)


class CreateWorkspaceEnforcedPolicyResultTypeDef(TypedDict):
    PolicySummary: WorkspaceEnforcedPolicySummaryTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class CreateWorkspaceImageResultTypeDef(TypedDict):
    ImageId: str
    Name: str
    Description: str
    OperatingSystem: OperatingSystemTypeDef
    State: WorkspaceImageStateType
    RequiredTenancy: WorkspaceImageRequiredTenancyType
    Created: datetime
    OwnerAccountId: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateWorkspacesPoolRequestTypeDef(TypedDict):
    PoolName: str
    Description: str
    BundleId: str
    DirectoryId: str
    Capacity: CapacityTypeDef
    Tags: NotRequired[Sequence[TagTypeDef]]
    ApplicationSettings: NotRequired[ApplicationSettingsRequestTypeDef]
    TimeoutSettings: NotRequired[TimeoutSettingsTypeDef]
    RunningMode: NotRequired[PoolsRunningModeType]


class UpdateWorkspacesPoolRequestTypeDef(TypedDict):
    PoolId: str
    Description: NotRequired[str]
    BundleId: NotRequired[str]
    DirectoryId: NotRequired[str]
    Capacity: NotRequired[CapacityTypeDef]
    ApplicationSettings: NotRequired[ApplicationSettingsRequestTypeDef]
    TimeoutSettings: NotRequired[TimeoutSettingsTypeDef]
    RunningMode: NotRequired[PoolsRunningModeType]


class DescribeAccountModificationsRequestPaginateTypeDef(TypedDict):
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class DescribeIpGroupsRequestPaginateTypeDef(TypedDict):
    GroupIds: NotRequired[Sequence[str]]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class DescribeWorkspaceBundlesRequestPaginateTypeDef(TypedDict):
    BundleIds: NotRequired[Sequence[str]]
    Owner: NotRequired[str]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class DescribeWorkspaceImagesRequestPaginateTypeDef(TypedDict):
    ImageIds: NotRequired[Sequence[str]]
    ImageType: NotRequired[ImageTypeType]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class DescribeWorkspacesConnectionStatusRequestPaginateTypeDef(TypedDict):
    WorkspaceIds: NotRequired[Sequence[str]]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class DescribeWorkspacesRequestPaginateTypeDef(TypedDict):
    WorkspaceIds: NotRequired[Sequence[str]]
    DirectoryId: NotRequired[str]
    UserName: NotRequired[str]
    BundleId: NotRequired[str]
    WorkspaceName: NotRequired[str]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListAccountLinksRequestPaginateTypeDef(TypedDict):
    LinkStatusFilter: NotRequired[Sequence[AccountLinkStatusEnumType]]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListAccountModelsRequestPaginateTypeDef(TypedDict):
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListAgentEnforcedPoliciesRequestPaginateTypeDef(TypedDict):
    Owner: NotRequired[ResourceOwnerTypeType]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListAgenticConnectorsRequestPaginateTypeDef(TypedDict):
    ActivationStatus: NotRequired[AgenticConnectorActivationStatusType]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListAgenticContextsRequestPaginateTypeDef(TypedDict):
    ContextType: NotRequired[AgenticContextTypeType]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListAgenticPersonaConfigurationsRequestPaginateTypeDef(TypedDict):
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListAvailableManagementCidrRangesRequestPaginateTypeDef(TypedDict):
    ManagementCidrRangeConstraint: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListSupportedModelsRequestPaginateTypeDef(TypedDict):
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListWorkspaceEnforcedPoliciesRequestPaginateTypeDef(TypedDict):
    Owner: NotRequired[ResourceOwnerTypeType]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class DescribeApplicationsResultTypeDef(TypedDict):
    Applications: list[WorkSpaceApplicationTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class DescribeClientBrandingResultTypeDef(TypedDict):
    DeviceTypeWindows: DefaultClientBrandingAttributesTypeDef
    DeviceTypeOsx: DefaultClientBrandingAttributesTypeDef
    DeviceTypeAndroid: DefaultClientBrandingAttributesTypeDef
    DeviceTypeIos: IosClientBrandingAttributesTypeDef
    DeviceTypeLinux: DefaultClientBrandingAttributesTypeDef
    DeviceTypeWeb: DefaultClientBrandingAttributesTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ImportClientBrandingResultTypeDef(TypedDict):
    DeviceTypeWindows: DefaultClientBrandingAttributesTypeDef
    DeviceTypeOsx: DefaultClientBrandingAttributesTypeDef
    DeviceTypeAndroid: DefaultClientBrandingAttributesTypeDef
    DeviceTypeIos: IosClientBrandingAttributesTypeDef
    DeviceTypeLinux: DefaultClientBrandingAttributesTypeDef
    DeviceTypeWeb: DefaultClientBrandingAttributesTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class DescribeCustomWorkspaceImageImportResultTypeDef(TypedDict):
    ImageId: str
    InfrastructureConfigurationArn: str
    State: CustomWorkspaceImageImportStateType
    StateMessage: str
    ProgressPercentage: int
    Created: datetime
    LastUpdatedTime: datetime
    ImageSource: ImageSourceIdentifierTypeDef
    ImageBuilderInstanceId: str
    ErrorDetails: list[CustomWorkspaceImageImportErrorDetailsTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


ImportCustomWorkspaceImageRequestTypeDef = TypedDict(
    "ImportCustomWorkspaceImageRequestTypeDef",
    {
        "ImageName": str,
        "ImageDescription": str,
        "ComputeType": ImageComputeTypeType,
        "Protocol": CustomImageProtocolType,
        "ImageSource": ImageSourceIdentifierTypeDef,
        "InfrastructureConfigurationArn": str,
        "Platform": Literal["WINDOWS"],
        "OsVersion": OSVersionType,
        "Tags": NotRequired[Sequence[TagTypeDef]],
        "ImageValidationMode": NotRequired[ImageValidationModeType],
    },
)


class DescribeWorkspaceDirectoriesRequestPaginateTypeDef(TypedDict):
    DirectoryIds: NotRequired[Sequence[str]]
    WorkspaceDirectoryNames: NotRequired[Sequence[str]]
    Limit: NotRequired[int]
    Filters: NotRequired[Sequence[DescribeWorkspaceDirectoriesFilterTypeDef]]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class DescribeWorkspaceDirectoriesRequestTypeDef(TypedDict):
    DirectoryIds: NotRequired[Sequence[str]]
    WorkspaceDirectoryNames: NotRequired[Sequence[str]]
    Limit: NotRequired[int]
    NextToken: NotRequired[str]
    Filters: NotRequired[Sequence[DescribeWorkspaceDirectoriesFilterTypeDef]]


class DescribeWorkspaceImagePermissionsResultTypeDef(TypedDict):
    ImageId: str
    ImagePermissions: list[ImagePermissionTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class DescribeWorkspacesConnectionStatusResultTypeDef(TypedDict):
    WorkspacesConnectionStatus: list[WorkspaceConnectionStatusTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class DescribeWorkspacesPoolsRequestTypeDef(TypedDict):
    PoolIds: NotRequired[Sequence[str]]
    Filters: NotRequired[Sequence[DescribeWorkspacesPoolsFilterTypeDef]]
    Limit: NotRequired[int]
    NextToken: NotRequired[str]


class RebootWorkspacesResultTypeDef(TypedDict):
    FailedRequests: list[FailedWorkspaceChangeRequestTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class RebuildWorkspacesResultTypeDef(TypedDict):
    FailedRequests: list[FailedWorkspaceChangeRequestTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class StartWorkspacesResultTypeDef(TypedDict):
    FailedRequests: list[FailedWorkspaceChangeRequestTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class StopWorkspacesResultTypeDef(TypedDict):
    FailedRequests: list[FailedWorkspaceChangeRequestTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class TerminateWorkspacesResultTypeDef(TypedDict):
    FailedRequests: list[FailedWorkspaceChangeRequestTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class WorkspacePropertiesOutputTypeDef(TypedDict):
    RunningMode: NotRequired[RunningModeType]
    RunningModeAutoStopTimeoutInMinutes: NotRequired[int]
    RootVolumeSizeGib: NotRequired[int]
    UserVolumeSizeGib: NotRequired[int]
    ComputeTypeName: NotRequired[ComputeType]
    Protocols: NotRequired[list[ProtocolType]]
    OperatingSystemName: NotRequired[OperatingSystemNameType]
    GlobalAccelerator: NotRequired[GlobalAcceleratorForWorkSpaceTypeDef]
    NestedVirtualizationEnabled: NotRequired[bool]


class WorkspacePropertiesTypeDef(TypedDict):
    RunningMode: NotRequired[RunningModeType]
    RunningModeAutoStopTimeoutInMinutes: NotRequired[int]
    RootVolumeSizeGib: NotRequired[int]
    UserVolumeSizeGib: NotRequired[int]
    ComputeTypeName: NotRequired[ComputeType]
    Protocols: NotRequired[Sequence[ProtocolType]]
    OperatingSystemName: NotRequired[OperatingSystemNameType]
    GlobalAccelerator: NotRequired[GlobalAcceleratorForWorkSpaceTypeDef]
    NestedVirtualizationEnabled: NotRequired[bool]


class InstalledApplicationsDifferenceTypeDef(TypedDict):
    RemovedApplications: NotRequired[list[WorkSpaceApplicationSummaryTypeDef]]


class ListSupportedModelsResultTypeDef(TypedDict):
    ModelSummaries: list[ModelSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListWorkspaceEnforcedPoliciesResultTypeDef(TypedDict):
    PolicySummaries: list[WorkspaceEnforcedPolicyListSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class RegisterWorkspaceDirectoryRequestTypeDef(TypedDict):
    DirectoryId: NotRequired[str]
    SubnetIds: NotRequired[Sequence[str]]
    EnableSelfService: NotRequired[bool]
    Tenancy: NotRequired[TenancyType]
    Tags: NotRequired[Sequence[TagTypeDef]]
    WorkspaceDirectoryName: NotRequired[str]
    WorkspaceDirectoryDescription: NotRequired[str]
    UserIdentityType: NotRequired[UserIdentityTypeType]
    WorkspaceOsUserMode: NotRequired[WorkspaceOSUserModeType]
    IdcInstanceArn: NotRequired[str]
    MicrosoftEntraConfig: NotRequired[MicrosoftEntraConfigTypeDef]
    WorkspaceType: NotRequired[WorkspaceTypeType]
    ActiveDirectoryConfig: NotRequired[ActiveDirectoryConfigTypeDef]


class ModifySamlPropertiesRequestTypeDef(TypedDict):
    ResourceId: str
    SamlProperties: NotRequired[SamlPropertiesTypeDef]
    PropertiesToDelete: NotRequired[Sequence[DeletableSamlPropertyType]]


class ModifySelfservicePermissionsRequestTypeDef(TypedDict):
    ResourceId: str
    SelfservicePermissions: SelfservicePermissionsTypeDef


class ModifyWorkspaceCreationPropertiesRequestTypeDef(TypedDict):
    ResourceId: str
    WorkspaceCreationProperties: WorkspaceCreationPropertiesTypeDef


class WorkspacesPoolSessionTypeDef(TypedDict):
    SessionId: str
    PoolId: str
    UserId: str
    AuthenticationType: NotRequired[Literal["SAML"]]
    ConnectionState: NotRequired[SessionConnectionStateType]
    InstanceId: NotRequired[str]
    ExpirationTime: NotRequired[datetime]
    NetworkAccessConfiguration: NotRequired[NetworkAccessConfigurationTypeDef]
    StartTime: NotRequired[datetime]


class RebootWorkspacesRequestTypeDef(TypedDict):
    RebootWorkspaceRequests: Sequence[RebootRequestTypeDef]


class RebuildRequestTypeDef(TypedDict):
    WorkspaceId: str
    SelectedSnapshotTimestamp: NotRequired[TimestampTypeDef]


class RestoreWorkspaceRequestTypeDef(TypedDict):
    WorkspaceId: str
    SelectedSnapshotTimestamp: NotRequired[TimestampTypeDef]


class StartWorkspacesRequestTypeDef(TypedDict):
    StartWorkspaceRequests: Sequence[StartRequestTypeDef]


class StopWorkspacesRequestTypeDef(TypedDict):
    StopWorkspaceRequests: Sequence[StopRequestTypeDef]


class StreamingPropertiesOutputTypeDef(TypedDict):
    StreamingExperiencePreferredProtocol: NotRequired[StreamingExperiencePreferredProtocolEnumType]
    UserSettings: NotRequired[list[UserSettingTypeDef]]
    StorageConnectors: NotRequired[list[StorageConnectorTypeDef]]
    GlobalAccelerator: NotRequired[GlobalAcceleratorForDirectoryTypeDef]


class StreamingPropertiesTypeDef(TypedDict):
    StreamingExperiencePreferredProtocol: NotRequired[StreamingExperiencePreferredProtocolEnumType]
    UserSettings: NotRequired[Sequence[UserSettingTypeDef]]
    StorageConnectors: NotRequired[Sequence[StorageConnectorTypeDef]]
    GlobalAccelerator: NotRequired[GlobalAcceleratorForDirectoryTypeDef]


class TerminateWorkspacesRequestTypeDef(TypedDict):
    TerminateWorkspaceRequests: Sequence[TerminateRequestTypeDef]


class WorkspaceImageTypeDef(TypedDict):
    ImageId: NotRequired[str]
    Name: NotRequired[str]
    Description: NotRequired[str]
    OperatingSystem: NotRequired[OperatingSystemTypeDef]
    State: NotRequired[WorkspaceImageStateType]
    RequiredTenancy: NotRequired[WorkspaceImageRequiredTenancyType]
    ErrorCode: NotRequired[str]
    ErrorMessage: NotRequired[str]
    Created: NotRequired[datetime]
    OwnerAccountId: NotRequired[str]
    Updates: NotRequired[UpdateResultTypeDef]
    ErrorDetails: NotRequired[list[ErrorDetailsTypeDef]]


class WorkspacesPoolTypeDef(TypedDict):
    PoolId: str
    PoolArn: str
    CapacityStatus: CapacityStatusTypeDef
    PoolName: str
    State: WorkspacesPoolStateType
    CreatedAt: datetime
    BundleId: str
    DirectoryId: str
    RunningMode: PoolsRunningModeType
    Description: NotRequired[str]
    Errors: NotRequired[list[WorkspacesPoolErrorTypeDef]]
    ApplicationSettings: NotRequired[ApplicationSettingsResponseTypeDef]
    TimeoutSettings: NotRequired[TimeoutSettingsTypeDef]


class WorkspaceAccessPropertiesOutputTypeDef(TypedDict):
    DeviceTypeWindows: NotRequired[AccessPropertyValueType]
    DeviceTypeOsx: NotRequired[AccessPropertyValueType]
    DeviceTypeWeb: NotRequired[AccessPropertyValueType]
    DeviceTypeIos: NotRequired[AccessPropertyValueType]
    DeviceTypeAndroid: NotRequired[AccessPropertyValueType]
    DeviceTypeChromeOs: NotRequired[AccessPropertyValueType]
    DeviceTypeZeroClient: NotRequired[AccessPropertyValueType]
    DeviceTypeLinux: NotRequired[AccessPropertyValueType]
    DeviceTypeWorkSpacesThinClient: NotRequired[AccessPropertyValueType]
    AccessEndpointConfig: NotRequired[AccessEndpointConfigOutputTypeDef]


class WorkspaceAccessPropertiesTypeDef(TypedDict):
    DeviceTypeWindows: NotRequired[AccessPropertyValueType]
    DeviceTypeOsx: NotRequired[AccessPropertyValueType]
    DeviceTypeWeb: NotRequired[AccessPropertyValueType]
    DeviceTypeIos: NotRequired[AccessPropertyValueType]
    DeviceTypeAndroid: NotRequired[AccessPropertyValueType]
    DeviceTypeChromeOs: NotRequired[AccessPropertyValueType]
    DeviceTypeZeroClient: NotRequired[AccessPropertyValueType]
    DeviceTypeLinux: NotRequired[AccessPropertyValueType]
    DeviceTypeWorkSpacesThinClient: NotRequired[AccessPropertyValueType]
    AccessEndpointConfig: NotRequired[AccessEndpointConfigTypeDef]


class BatchGetAgenticConnectorResultTypeDef(TypedDict):
    Connectors: list[AgenticConnectorTypeDef]
    Errors: list[AgenticConnectorErrorTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateAgenticConnectorActivationStatusResultTypeDef(TypedDict):
    AgenticConnector: AgenticConnectorTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetAgenticWorkspaceConfigurationResultTypeDef(TypedDict):
    AgenticWorkspaceConfiguration: AgenticWorkspaceConfigurationTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class DescribeApplicationAssociationsResultTypeDef(TypedDict):
    Associations: list[ApplicationResourceAssociationTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class DescribeBundleAssociationsResultTypeDef(TypedDict):
    Associations: list[BundleResourceAssociationTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class DescribeImageAssociationsResultTypeDef(TypedDict):
    Associations: list[ImageResourceAssociationTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class AssociateWorkspaceApplicationResultTypeDef(TypedDict):
    Association: WorkspaceResourceAssociationTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class DescribeWorkspaceAssociationsResultTypeDef(TypedDict):
    Associations: list[WorkspaceResourceAssociationTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class DisassociateWorkspaceApplicationResultTypeDef(TypedDict):
    Association: WorkspaceResourceAssociationTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class WorkSpaceApplicationDeploymentTypeDef(TypedDict):
    Associations: NotRequired[list[WorkspaceResourceAssociationTypeDef]]


class DescribeIpGroupsResultTypeDef(TypedDict):
    Result: list[WorkspacesIpGroupTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ImportClientBrandingRequestTypeDef(TypedDict):
    ResourceId: str
    DeviceTypeWindows: NotRequired[DefaultImportClientBrandingAttributesTypeDef]
    DeviceTypeOsx: NotRequired[DefaultImportClientBrandingAttributesTypeDef]
    DeviceTypeAndroid: NotRequired[DefaultImportClientBrandingAttributesTypeDef]
    DeviceTypeIos: NotRequired[IosImportClientBrandingAttributesTypeDef]
    DeviceTypeLinux: NotRequired[DefaultImportClientBrandingAttributesTypeDef]
    DeviceTypeWeb: NotRequired[DefaultImportClientBrandingAttributesTypeDef]


class DescribeClientPropertiesResultTypeDef(TypedDict):
    ClientPropertiesList: list[ClientPropertiesResultTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class DescribeConnectionAliasesResultTypeDef(TypedDict):
    ConnectionAliases: list[ConnectionAliasTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class FailedCreateStandbyWorkspacesRequestTypeDef(TypedDict):
    StandbyWorkspaceRequest: NotRequired[StandbyWorkspaceOutputTypeDef]
    ErrorCode: NotRequired[str]
    ErrorMessage: NotRequired[str]


StandbyWorkspaceUnionTypeDef = Union[StandbyWorkspaceTypeDef, StandbyWorkspaceOutputTypeDef]


class CreateWorkspaceBundleResultTypeDef(TypedDict):
    WorkspaceBundle: WorkspaceBundleTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class DescribeWorkspaceBundlesResultTypeDef(TypedDict):
    Bundles: list[WorkspaceBundleTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class WorkspaceRequestOutputTypeDef(TypedDict):
    DirectoryId: str
    UserName: str
    BundleId: str
    VolumeEncryptionKey: NotRequired[str]
    UserVolumeEncryptionEnabled: NotRequired[bool]
    RootVolumeEncryptionEnabled: NotRequired[bool]
    WorkspaceProperties: NotRequired[WorkspacePropertiesOutputTypeDef]
    Tags: NotRequired[list[TagTypeDef]]
    WorkspaceName: NotRequired[str]
    Ipv6Address: NotRequired[str]
    AgenticPersonaConfigurationId: NotRequired[str]
    IamProperties: NotRequired[IamPropertiesTypeDef]


class WorkspaceTypeDef(TypedDict):
    WorkspaceId: NotRequired[str]
    DirectoryId: NotRequired[str]
    UserName: NotRequired[str]
    IpAddress: NotRequired[str]
    Ipv6Address: NotRequired[str]
    State: NotRequired[WorkspaceStateType]
    BundleId: NotRequired[str]
    SubnetId: NotRequired[str]
    ErrorMessage: NotRequired[str]
    ErrorCode: NotRequired[str]
    ComputerName: NotRequired[str]
    VolumeEncryptionKey: NotRequired[str]
    UserVolumeEncryptionEnabled: NotRequired[bool]
    RootVolumeEncryptionEnabled: NotRequired[bool]
    WorkspaceName: NotRequired[str]
    IamProperties: NotRequired[IamPropertiesTypeDef]
    WorkspaceProperties: NotRequired[WorkspacePropertiesOutputTypeDef]
    ModificationStates: NotRequired[list[ModificationStateTypeDef]]
    RelatedWorkspaces: NotRequired[list[RelatedWorkspacePropertiesTypeDef]]
    DataReplicationSettings: NotRequired[DataReplicationSettingsTypeDef]
    StandbyWorkspacesProperties: NotRequired[list[StandbyWorkspacesPropertiesTypeDef]]
    WorkspaceCategory: NotRequired[WorkspaceCategoryType]


WorkspacePropertiesUnionTypeDef = Union[
    WorkspacePropertiesTypeDef, WorkspacePropertiesOutputTypeDef
]


class SnapshotPropertyDifferenceDetailsTypeDef(TypedDict):
    InstalledApplications: NotRequired[InstalledApplicationsDifferenceTypeDef]


class DescribeWorkspacesPoolSessionsResultTypeDef(TypedDict):
    Sessions: list[WorkspacesPoolSessionTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class RebuildWorkspacesRequestTypeDef(TypedDict):
    RebuildWorkspaceRequests: Sequence[RebuildRequestTypeDef]


StreamingPropertiesUnionTypeDef = Union[
    StreamingPropertiesTypeDef, StreamingPropertiesOutputTypeDef
]


class DescribeWorkspaceImagesResultTypeDef(TypedDict):
    Images: list[WorkspaceImageTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class CreateWorkspacesPoolResultTypeDef(TypedDict):
    WorkspacesPool: WorkspacesPoolTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class DescribeWorkspacesPoolsResultTypeDef(TypedDict):
    WorkspacesPools: list[WorkspacesPoolTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class UpdateWorkspacesPoolResultTypeDef(TypedDict):
    WorkspacesPool: WorkspacesPoolTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class WorkspaceDirectoryTypeDef(TypedDict):
    DirectoryId: NotRequired[str]
    Alias: NotRequired[str]
    DirectoryName: NotRequired[str]
    RegistrationCode: NotRequired[str]
    SubnetIds: NotRequired[list[str]]
    DnsIpAddresses: NotRequired[list[str]]
    DnsIpv6Addresses: NotRequired[list[str]]
    CustomerUserName: NotRequired[str]
    IamRoleId: NotRequired[str]
    DirectoryType: NotRequired[WorkspaceDirectoryTypeType]
    WorkspaceSecurityGroupId: NotRequired[str]
    State: NotRequired[WorkspaceDirectoryStateType]
    WorkspaceCreationProperties: NotRequired[DefaultWorkspaceCreationPropertiesTypeDef]
    ipGroupIds: NotRequired[list[str]]
    WorkspaceAccessProperties: NotRequired[WorkspaceAccessPropertiesOutputTypeDef]
    Tenancy: NotRequired[TenancyType]
    SelfservicePermissions: NotRequired[SelfservicePermissionsTypeDef]
    SamlProperties: NotRequired[SamlPropertiesTypeDef]
    CertificateBasedAuthProperties: NotRequired[CertificateBasedAuthPropertiesTypeDef]
    EndpointEncryptionMode: NotRequired[EndpointEncryptionModeType]
    MicrosoftEntraConfig: NotRequired[MicrosoftEntraConfigTypeDef]
    WorkspaceDirectoryName: NotRequired[str]
    WorkspaceDirectoryDescription: NotRequired[str]
    UserIdentityType: NotRequired[UserIdentityTypeType]
    WorkspaceType: NotRequired[WorkspaceTypeType]
    IDCConfig: NotRequired[IDCConfigTypeDef]
    ActiveDirectoryConfig: NotRequired[ActiveDirectoryConfigTypeDef]
    StreamingProperties: NotRequired[StreamingPropertiesOutputTypeDef]
    WorkspaceOsUserMode: NotRequired[WorkspaceOSUserModeType]
    IamProperties: NotRequired[IamPropertiesTypeDef]
    ErrorMessage: NotRequired[str]


WorkspaceAccessPropertiesUnionTypeDef = Union[
    WorkspaceAccessPropertiesTypeDef, WorkspaceAccessPropertiesOutputTypeDef
]


class DeployWorkspaceApplicationsResultTypeDef(TypedDict):
    Deployment: WorkSpaceApplicationDeploymentTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class CreateStandbyWorkspacesResultTypeDef(TypedDict):
    FailedStandbyRequests: list[FailedCreateStandbyWorkspacesRequestTypeDef]
    PendingStandbyRequests: list[PendingCreateStandbyWorkspacesRequestTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class CreateStandbyWorkspacesRequestTypeDef(TypedDict):
    PrimaryRegion: str
    StandbyWorkspaces: Sequence[StandbyWorkspaceUnionTypeDef]


class FailedCreateWorkspaceRequestTypeDef(TypedDict):
    WorkspaceRequest: NotRequired[WorkspaceRequestOutputTypeDef]
    ErrorCode: NotRequired[str]
    ErrorMessage: NotRequired[str]


class DescribeWorkspacesResultTypeDef(TypedDict):
    Workspaces: list[WorkspaceTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ModifyWorkspacePropertiesRequestTypeDef(TypedDict):
    WorkspaceId: str
    WorkspaceProperties: NotRequired[WorkspacePropertiesUnionTypeDef]
    DataReplication: NotRequired[DataReplicationType]


class WorkspaceRequestTypeDef(TypedDict):
    DirectoryId: str
    UserName: str
    BundleId: str
    VolumeEncryptionKey: NotRequired[str]
    UserVolumeEncryptionEnabled: NotRequired[bool]
    RootVolumeEncryptionEnabled: NotRequired[bool]
    WorkspaceProperties: NotRequired[WorkspacePropertiesUnionTypeDef]
    Tags: NotRequired[Sequence[TagTypeDef]]
    WorkspaceName: NotRequired[str]
    Ipv6Address: NotRequired[str]
    AgenticPersonaConfigurationId: NotRequired[str]
    IamProperties: NotRequired[IamPropertiesTypeDef]


class SnapshotPropertyDifferenceTypeDef(TypedDict):
    PropertyName: NotRequired[SnapshotPropertyNameType]
    Details: NotRequired[SnapshotPropertyDifferenceDetailsTypeDef]


class ModifyStreamingPropertiesRequestTypeDef(TypedDict):
    ResourceId: str
    StreamingProperties: NotRequired[StreamingPropertiesUnionTypeDef]


class DescribeWorkspaceDirectoriesResultTypeDef(TypedDict):
    Directories: list[WorkspaceDirectoryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ModifyWorkspaceAccessPropertiesRequestTypeDef(TypedDict):
    ResourceId: str
    WorkspaceAccessProperties: WorkspaceAccessPropertiesUnionTypeDef


class CreateWorkspacesResultTypeDef(TypedDict):
    FailedRequests: list[FailedCreateWorkspaceRequestTypeDef]
    PendingRequests: list[WorkspaceTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


WorkspaceRequestUnionTypeDef = Union[WorkspaceRequestTypeDef, WorkspaceRequestOutputTypeDef]


class SnapshotPropertiesTypeDef(TypedDict):
    PropertyDifferences: NotRequired[list[SnapshotPropertyDifferenceTypeDef]]


class CreateWorkspacesRequestTypeDef(TypedDict):
    Workspaces: Sequence[WorkspaceRequestUnionTypeDef]


class SnapshotTypeDef(TypedDict):
    SnapshotTime: NotRequired[datetime]
    ExpirationTime: NotRequired[datetime]
    SnapshotProperties: NotRequired[SnapshotPropertiesTypeDef]


class DescribeWorkspaceSnapshotsResultTypeDef(TypedDict):
    RebuildSnapshots: list[SnapshotTypeDef]
    RestoreSnapshots: list[SnapshotTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
