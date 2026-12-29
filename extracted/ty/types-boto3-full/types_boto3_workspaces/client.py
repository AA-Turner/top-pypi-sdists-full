"""
Type annotations for workspaces service Client.

[Documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from boto3.session import Session
    from types_boto3_workspaces.client import WorkSpacesClient

    session = Session()
    client: WorkSpacesClient = session.client("workspaces")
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
    DescribeAccountModificationsPaginator,
    DescribeIpGroupsPaginator,
    DescribeWorkspaceBundlesPaginator,
    DescribeWorkspaceDirectoriesPaginator,
    DescribeWorkspaceImagesPaginator,
    DescribeWorkspacesConnectionStatusPaginator,
    DescribeWorkspacesPaginator,
    ListAccountLinksPaginator,
    ListAccountModelsPaginator,
    ListAgentEnforcedPoliciesPaginator,
    ListAgenticConnectorsPaginator,
    ListAgenticContextsPaginator,
    ListAgenticPersonaConfigurationsPaginator,
    ListAvailableManagementCidrRangesPaginator,
    ListSupportedModelsPaginator,
    ListWorkspaceEnforcedPoliciesPaginator,
)
from .type_defs import (
    AcceptAccountLinkInvitationRequestTypeDef,
    AcceptAccountLinkInvitationResultTypeDef,
    AssociateAccountModelsRequestTypeDef,
    AssociateAgentEnforcedPolicyRequestTypeDef,
    AssociateConnectionAliasRequestTypeDef,
    AssociateConnectionAliasResultTypeDef,
    AssociateIpGroupsRequestTypeDef,
    AssociateWorkspaceAgenticConnectorsRequestTypeDef,
    AssociateWorkspaceAgenticContextsRequestTypeDef,
    AssociateWorkspaceApplicationRequestTypeDef,
    AssociateWorkspaceApplicationResultTypeDef,
    AssociateWorkspaceEnforcedPolicyRequestTypeDef,
    AssociateWorkspaceModelsRequestTypeDef,
    AuthorizeIpRulesRequestTypeDef,
    BatchGetAgentEnforcedPolicyRequestTypeDef,
    BatchGetAgentEnforcedPolicyResultTypeDef,
    BatchGetAgenticConnectorRequestTypeDef,
    BatchGetAgenticConnectorResultTypeDef,
    BatchGetAgenticContextMetadataRequestTypeDef,
    BatchGetAgenticContextMetadataResultTypeDef,
    BatchGetAgenticPersonaConfigurationRequestTypeDef,
    BatchGetAgenticPersonaConfigurationResultTypeDef,
    BatchGetAgentRuntimeRequestTypeDef,
    BatchGetAgentRuntimeResultTypeDef,
    BatchGetModelRequestTypeDef,
    BatchGetModelResultTypeDef,
    BatchGetWorkspaceEnforcedPolicyRequestTypeDef,
    BatchGetWorkspaceEnforcedPolicyResultTypeDef,
    CopyWorkspaceImageRequestTypeDef,
    CopyWorkspaceImageResultTypeDef,
    CreateAccountLinkInvitationRequestTypeDef,
    CreateAccountLinkInvitationResultTypeDef,
    CreateAgentEnforcedPolicyRequestTypeDef,
    CreateAgentEnforcedPolicyResultTypeDef,
    CreateAgenticContextRequestTypeDef,
    CreateAgenticContextResultTypeDef,
    CreateAgenticPersonaConfigurationRequestTypeDef,
    CreateAgenticPersonaConfigurationResultTypeDef,
    CreateConnectClientAddInRequestTypeDef,
    CreateConnectClientAddInResultTypeDef,
    CreateConnectionAliasRequestTypeDef,
    CreateConnectionAliasResultTypeDef,
    CreateIpGroupRequestTypeDef,
    CreateIpGroupResultTypeDef,
    CreateStandbyWorkspacesRequestTypeDef,
    CreateStandbyWorkspacesResultTypeDef,
    CreateTagsRequestTypeDef,
    CreateUpdatedWorkspaceImageRequestTypeDef,
    CreateUpdatedWorkspaceImageResultTypeDef,
    CreateWorkspaceBundleRequestTypeDef,
    CreateWorkspaceBundleResultTypeDef,
    CreateWorkspaceEnforcedPolicyRequestTypeDef,
    CreateWorkspaceEnforcedPolicyResultTypeDef,
    CreateWorkspaceImageRequestTypeDef,
    CreateWorkspaceImageResultTypeDef,
    CreateWorkspacesPoolRequestTypeDef,
    CreateWorkspacesPoolResultTypeDef,
    CreateWorkspacesRequestTypeDef,
    CreateWorkspacesResultTypeDef,
    DeleteAccountLinkInvitationRequestTypeDef,
    DeleteAccountLinkInvitationResultTypeDef,
    DeleteAgentEnforcedPolicyRequestTypeDef,
    DeleteAgenticContextRequestTypeDef,
    DeleteAgenticPersonaConfigurationRequestTypeDef,
    DeleteClientBrandingRequestTypeDef,
    DeleteConnectClientAddInRequestTypeDef,
    DeleteConnectionAliasRequestTypeDef,
    DeleteIpGroupRequestTypeDef,
    DeleteTagsRequestTypeDef,
    DeleteWorkspaceBundleRequestTypeDef,
    DeleteWorkspaceEnforcedPolicyRequestTypeDef,
    DeleteWorkspaceImageRequestTypeDef,
    DeployWorkspaceApplicationsRequestTypeDef,
    DeployWorkspaceApplicationsResultTypeDef,
    DeregisterWorkspaceDirectoryRequestTypeDef,
    DescribeAccountModificationsRequestTypeDef,
    DescribeAccountModificationsResultTypeDef,
    DescribeAccountResultTypeDef,
    DescribeApplicationAssociationsRequestTypeDef,
    DescribeApplicationAssociationsResultTypeDef,
    DescribeApplicationsRequestTypeDef,
    DescribeApplicationsResultTypeDef,
    DescribeBundleAssociationsRequestTypeDef,
    DescribeBundleAssociationsResultTypeDef,
    DescribeClientBrandingRequestTypeDef,
    DescribeClientBrandingResultTypeDef,
    DescribeClientPropertiesRequestTypeDef,
    DescribeClientPropertiesResultTypeDef,
    DescribeConnectClientAddInsRequestTypeDef,
    DescribeConnectClientAddInsResultTypeDef,
    DescribeConnectionAliasesRequestTypeDef,
    DescribeConnectionAliasesResultTypeDef,
    DescribeConnectionAliasPermissionsRequestTypeDef,
    DescribeConnectionAliasPermissionsResultTypeDef,
    DescribeCustomWorkspaceImageImportRequestTypeDef,
    DescribeCustomWorkspaceImageImportResultTypeDef,
    DescribeImageAssociationsRequestTypeDef,
    DescribeImageAssociationsResultTypeDef,
    DescribeIpGroupsRequestTypeDef,
    DescribeIpGroupsResultTypeDef,
    DescribeTagsRequestTypeDef,
    DescribeTagsResultTypeDef,
    DescribeWorkspaceAssociationsRequestTypeDef,
    DescribeWorkspaceAssociationsResultTypeDef,
    DescribeWorkspaceBundlesRequestTypeDef,
    DescribeWorkspaceBundlesResultTypeDef,
    DescribeWorkspaceDirectoriesRequestTypeDef,
    DescribeWorkspaceDirectoriesResultTypeDef,
    DescribeWorkspaceImagePermissionsRequestTypeDef,
    DescribeWorkspaceImagePermissionsResultTypeDef,
    DescribeWorkspaceImagesRequestTypeDef,
    DescribeWorkspaceImagesResultTypeDef,
    DescribeWorkspacesConnectionStatusRequestTypeDef,
    DescribeWorkspacesConnectionStatusResultTypeDef,
    DescribeWorkspaceSnapshotsRequestTypeDef,
    DescribeWorkspaceSnapshotsResultTypeDef,
    DescribeWorkspacesPoolSessionsRequestTypeDef,
    DescribeWorkspacesPoolSessionsResultTypeDef,
    DescribeWorkspacesPoolsRequestTypeDef,
    DescribeWorkspacesPoolsResultTypeDef,
    DescribeWorkspacesRequestTypeDef,
    DescribeWorkspacesResultTypeDef,
    DisassociateAccountModelsRequestTypeDef,
    DisassociateConnectionAliasRequestTypeDef,
    DisassociateIpGroupsRequestTypeDef,
    DisassociateWorkspaceAgenticConnectorsRequestTypeDef,
    DisassociateWorkspaceAgenticContextsRequestTypeDef,
    DisassociateWorkspaceApplicationRequestTypeDef,
    DisassociateWorkspaceApplicationResultTypeDef,
    DisassociateWorkspaceModelsRequestTypeDef,
    GetAccountLinkRequestTypeDef,
    GetAccountLinkResultTypeDef,
    GetAgenticAccountSetupResultTypeDef,
    GetAgenticContextRequestTypeDef,
    GetAgenticContextResultTypeDef,
    GetAgenticWorkspaceConfigurationRequestTypeDef,
    GetAgenticWorkspaceConfigurationResultTypeDef,
    ImportClientBrandingRequestTypeDef,
    ImportClientBrandingResultTypeDef,
    ImportCustomWorkspaceImageRequestTypeDef,
    ImportCustomWorkspaceImageResultTypeDef,
    ImportWorkspaceImageRequestTypeDef,
    ImportWorkspaceImageResultTypeDef,
    ListAccountLinksRequestTypeDef,
    ListAccountLinksResultTypeDef,
    ListAccountModelsRequestTypeDef,
    ListAccountModelsResultTypeDef,
    ListAgentEnforcedPoliciesRequestTypeDef,
    ListAgentEnforcedPoliciesResultTypeDef,
    ListAgenticConnectorsRequestTypeDef,
    ListAgenticConnectorsResultTypeDef,
    ListAgenticContextsRequestTypeDef,
    ListAgenticContextsResultTypeDef,
    ListAgenticPersonaConfigurationsRequestTypeDef,
    ListAgenticPersonaConfigurationsResultTypeDef,
    ListAvailableManagementCidrRangesRequestTypeDef,
    ListAvailableManagementCidrRangesResultTypeDef,
    ListSupportedModelsRequestTypeDef,
    ListSupportedModelsResultTypeDef,
    ListWorkspaceEnforcedPoliciesRequestTypeDef,
    ListWorkspaceEnforcedPoliciesResultTypeDef,
    MigrateWorkspaceRequestTypeDef,
    MigrateWorkspaceResultTypeDef,
    ModifyAccountRequestTypeDef,
    ModifyAccountResultTypeDef,
    ModifyCertificateBasedAuthPropertiesRequestTypeDef,
    ModifyClientPropertiesRequestTypeDef,
    ModifyEndpointEncryptionModeRequestTypeDef,
    ModifySamlPropertiesRequestTypeDef,
    ModifySelfservicePermissionsRequestTypeDef,
    ModifyStreamingPropertiesRequestTypeDef,
    ModifyWorkspaceAccessPropertiesRequestTypeDef,
    ModifyWorkspaceCreationPropertiesRequestTypeDef,
    ModifyWorkspaceIamPropertiesRequestTypeDef,
    ModifyWorkspacePropertiesRequestTypeDef,
    ModifyWorkspaceStateRequestTypeDef,
    RebootWorkspacesRequestTypeDef,
    RebootWorkspacesResultTypeDef,
    RebuildWorkspacesRequestTypeDef,
    RebuildWorkspacesResultTypeDef,
    RegisterWorkspaceDirectoryRequestTypeDef,
    RegisterWorkspaceDirectoryResultTypeDef,
    RejectAccountLinkInvitationRequestTypeDef,
    RejectAccountLinkInvitationResultTypeDef,
    RestoreWorkspaceRequestTypeDef,
    RevokeIpRulesRequestTypeDef,
    StartAgenticAccountSetupRequestTypeDef,
    StartAgenticAccountSetupResultTypeDef,
    StartWorkspacesPoolRequestTypeDef,
    StartWorkspacesRequestTypeDef,
    StartWorkspacesResultTypeDef,
    StopWorkspacesPoolRequestTypeDef,
    StopWorkspacesRequestTypeDef,
    StopWorkspacesResultTypeDef,
    TerminateWorkspacesPoolRequestTypeDef,
    TerminateWorkspacesPoolSessionRequestTypeDef,
    TerminateWorkspacesRequestTypeDef,
    TerminateWorkspacesResultTypeDef,
    UpdateAgenticConnectorActivationStatusRequestTypeDef,
    UpdateAgenticConnectorActivationStatusResultTypeDef,
    UpdateConnectClientAddInRequestTypeDef,
    UpdateConnectionAliasPermissionRequestTypeDef,
    UpdateRulesOfIpGroupRequestTypeDef,
    UpdateWorkspaceBundleRequestTypeDef,
    UpdateWorkspaceImagePermissionRequestTypeDef,
    UpdateWorkspacesPoolRequestTypeDef,
    UpdateWorkspacesPoolResultTypeDef,
)

if sys.version_info >= (3, 12):
    from typing import Literal, Unpack
else:
    from typing_extensions import Literal, Unpack


__all__ = ("WorkSpacesClient",)


class Exceptions(BaseClientExceptions):
    AccessDeniedException: type[BotocoreClientError]
    ApplicationNotSupportedException: type[BotocoreClientError]
    ClientError: type[BotocoreClientError]
    ComputeNotCompatibleException: type[BotocoreClientError]
    ConflictException: type[BotocoreClientError]
    IncompatibleApplicationsException: type[BotocoreClientError]
    InternalServerException: type[BotocoreClientError]
    InvalidParameterCombinationException: type[BotocoreClientError]
    InvalidParameterValuesException: type[BotocoreClientError]
    InvalidResourceStateException: type[BotocoreClientError]
    OperatingSystemNotCompatibleException: type[BotocoreClientError]
    OperationInProgressException: type[BotocoreClientError]
    OperationNotSupportedException: type[BotocoreClientError]
    PolicyApplyFailedException: type[BotocoreClientError]
    ResourceAlreadyExistsException: type[BotocoreClientError]
    ResourceAssociatedException: type[BotocoreClientError]
    ResourceCreationFailedException: type[BotocoreClientError]
    ResourceInUseException: type[BotocoreClientError]
    ResourceLimitExceededException: type[BotocoreClientError]
    ResourceNotFoundException: type[BotocoreClientError]
    ResourceUnavailableException: type[BotocoreClientError]
    ServiceQuotaExceededException: type[BotocoreClientError]
    ThrottlingException: type[BotocoreClientError]
    UnsupportedNetworkConfigurationException: type[BotocoreClientError]
    UnsupportedWorkspaceConfigurationException: type[BotocoreClientError]
    ValidationException: type[BotocoreClientError]
    WorkspacesDefaultRoleNotFoundException: type[BotocoreClientError]


class WorkSpacesClient(BaseClient):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces.html#WorkSpaces.Client)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/)
    """

    meta: ClientMeta

    @property
    def exceptions(self) -> Exceptions:
        """
        WorkSpacesClient exceptions.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces.html#WorkSpaces.Client)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#exceptions)
        """

    def can_paginate(self, operation_name: str) -> bool:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/can_paginate.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#can_paginate)
        """

    def generate_presigned_url(
        self,
        ClientMethod: str,
        Params: Mapping[str, Any] = ...,
        ExpiresIn: int = 3600,
        HttpMethod: str = ...,
    ) -> str:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/generate_presigned_url.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#generate_presigned_url)
        """

    def accept_account_link_invitation(
        self, **kwargs: Unpack[AcceptAccountLinkInvitationRequestTypeDef]
    ) -> AcceptAccountLinkInvitationResultTypeDef:
        """
        Accepts the account link invitation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/accept_account_link_invitation.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#accept_account_link_invitation)
        """

    def associate_account_models(
        self, **kwargs: Unpack[AssociateAccountModelsRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Adds models from the supported model catalog to your account's model list.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/associate_account_models.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#associate_account_models)
        """

    def associate_agent_enforced_policy(
        self, **kwargs: Unpack[AssociateAgentEnforcedPolicyRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Associates an agent-enforced policy with the specified WorkSpace, replacing its
        current agent-enforced policy.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/associate_agent_enforced_policy.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#associate_agent_enforced_policy)
        """

    def associate_connection_alias(
        self, **kwargs: Unpack[AssociateConnectionAliasRequestTypeDef]
    ) -> AssociateConnectionAliasResultTypeDef:
        """
        Associates the specified connection alias with the specified directory to
        enable cross-Region redirection.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/associate_connection_alias.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#associate_connection_alias)
        """

    def associate_ip_groups(
        self, **kwargs: Unpack[AssociateIpGroupsRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Associates the specified IP access control group with the specified directory.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/associate_ip_groups.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#associate_ip_groups)
        """

    def associate_workspace_agentic_connectors(
        self, **kwargs: Unpack[AssociateWorkspaceAgenticConnectorsRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Associates agentic connectors with the specified WorkSpace.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/associate_workspace_agentic_connectors.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#associate_workspace_agentic_connectors)
        """

    def associate_workspace_agentic_contexts(
        self, **kwargs: Unpack[AssociateWorkspaceAgenticContextsRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Associates agentic contexts with the specified WorkSpace.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/associate_workspace_agentic_contexts.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#associate_workspace_agentic_contexts)
        """

    def associate_workspace_application(
        self, **kwargs: Unpack[AssociateWorkspaceApplicationRequestTypeDef]
    ) -> AssociateWorkspaceApplicationResultTypeDef:
        """
        Associates the specified application to the specified WorkSpace.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/associate_workspace_application.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#associate_workspace_application)
        """

    def associate_workspace_enforced_policy(
        self, **kwargs: Unpack[AssociateWorkspaceEnforcedPolicyRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Associates a WorkSpace-enforced policy with the specified WorkSpace, replacing
        its current WorkSpace-enforced policy.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/associate_workspace_enforced_policy.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#associate_workspace_enforced_policy)
        """

    def associate_workspace_models(
        self, **kwargs: Unpack[AssociateWorkspaceModelsRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Associates models with the specified WorkSpace.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/associate_workspace_models.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#associate_workspace_models)
        """

    def authorize_ip_rules(
        self, **kwargs: Unpack[AuthorizeIpRulesRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Adds one or more rules to the specified IP access control group.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/authorize_ip_rules.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#authorize_ip_rules)
        """

    def batch_get_agent_enforced_policy(
        self, **kwargs: Unpack[BatchGetAgentEnforcedPolicyRequestTypeDef]
    ) -> BatchGetAgentEnforcedPolicyResultTypeDef:
        """
        Describes the specified agent-enforced policies.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/batch_get_agent_enforced_policy.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#batch_get_agent_enforced_policy)
        """

    def batch_get_agent_runtime(
        self, **kwargs: Unpack[BatchGetAgentRuntimeRequestTypeDef]
    ) -> BatchGetAgentRuntimeResultTypeDef:
        """
        Describes the specified agent runtimes.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/batch_get_agent_runtime.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#batch_get_agent_runtime)
        """

    def batch_get_agentic_connector(
        self, **kwargs: Unpack[BatchGetAgenticConnectorRequestTypeDef]
    ) -> BatchGetAgenticConnectorResultTypeDef:
        """
        Describes the specified agentic connectors.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/batch_get_agentic_connector.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#batch_get_agentic_connector)
        """

    def batch_get_agentic_context_metadata(
        self, **kwargs: Unpack[BatchGetAgenticContextMetadataRequestTypeDef]
    ) -> BatchGetAgenticContextMetadataResultTypeDef:
        """
        Describes the specified agentic contexts, without their bodies.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/batch_get_agentic_context_metadata.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#batch_get_agentic_context_metadata)
        """

    def batch_get_agentic_persona_configuration(
        self, **kwargs: Unpack[BatchGetAgenticPersonaConfigurationRequestTypeDef]
    ) -> BatchGetAgenticPersonaConfigurationResultTypeDef:
        """
        Describes the specified agentic persona configurations.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/batch_get_agentic_persona_configuration.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#batch_get_agentic_persona_configuration)
        """

    def batch_get_model(
        self, **kwargs: Unpack[BatchGetModelRequestTypeDef]
    ) -> BatchGetModelResultTypeDef:
        """
        Describes the specified models from the supported model catalog.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/batch_get_model.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#batch_get_model)
        """

    def batch_get_workspace_enforced_policy(
        self, **kwargs: Unpack[BatchGetWorkspaceEnforcedPolicyRequestTypeDef]
    ) -> BatchGetWorkspaceEnforcedPolicyResultTypeDef:
        """
        Describes the specified WorkSpace-enforced policies.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/batch_get_workspace_enforced_policy.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#batch_get_workspace_enforced_policy)
        """

    def copy_workspace_image(
        self, **kwargs: Unpack[CopyWorkspaceImageRequestTypeDef]
    ) -> CopyWorkspaceImageResultTypeDef:
        """
        Copies the specified image from the specified Region to the current Region.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/copy_workspace_image.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#copy_workspace_image)
        """

    def create_account_link_invitation(
        self, **kwargs: Unpack[CreateAccountLinkInvitationRequestTypeDef]
    ) -> CreateAccountLinkInvitationResultTypeDef:
        """
        Creates the account link invitation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/create_account_link_invitation.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#create_account_link_invitation)
        """

    def create_agent_enforced_policy(
        self, **kwargs: Unpack[CreateAgentEnforcedPolicyRequestTypeDef]
    ) -> CreateAgentEnforcedPolicyResultTypeDef:
        """
        Creates an agent-enforced policy, which the agent on the WorkSpace applies.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/create_agent_enforced_policy.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#create_agent_enforced_policy)
        """

    def create_agentic_context(
        self, **kwargs: Unpack[CreateAgenticContextRequestTypeDef]
    ) -> CreateAgenticContextResultTypeDef:
        """
        Creates an agentic context, which is Markdown content that the service writes
        to a file on the WorkSpace for the agent to use.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/create_agentic_context.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#create_agentic_context)
        """

    def create_agentic_persona_configuration(
        self, **kwargs: Unpack[CreateAgenticPersonaConfigurationRequestTypeDef]
    ) -> CreateAgenticPersonaConfigurationResultTypeDef:
        """
        Creates an Amazon WorkSpaces agentic persona configuration with the specified
        models, connectors, contexts, and enforced policies.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/create_agentic_persona_configuration.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#create_agentic_persona_configuration)
        """

    def create_connect_client_add_in(
        self, **kwargs: Unpack[CreateConnectClientAddInRequestTypeDef]
    ) -> CreateConnectClientAddInResultTypeDef:
        """
        Creates a client-add-in for Connect Customer within a directory.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/create_connect_client_add_in.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#create_connect_client_add_in)
        """

    def create_connection_alias(
        self, **kwargs: Unpack[CreateConnectionAliasRequestTypeDef]
    ) -> CreateConnectionAliasResultTypeDef:
        """
        Creates the specified connection alias for use with cross-Region redirection.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/create_connection_alias.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#create_connection_alias)
        """

    def create_ip_group(
        self, **kwargs: Unpack[CreateIpGroupRequestTypeDef]
    ) -> CreateIpGroupResultTypeDef:
        """
        Creates an IP access control group.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/create_ip_group.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#create_ip_group)
        """

    def create_standby_workspaces(
        self, **kwargs: Unpack[CreateStandbyWorkspacesRequestTypeDef]
    ) -> CreateStandbyWorkspacesResultTypeDef:
        """
        Creates a standby WorkSpace in a secondary Region.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/create_standby_workspaces.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#create_standby_workspaces)
        """

    def create_tags(self, **kwargs: Unpack[CreateTagsRequestTypeDef]) -> dict[str, Any]:
        """
        Creates the specified tags for the specified WorkSpaces resource.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/create_tags.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#create_tags)
        """

    def create_updated_workspace_image(
        self, **kwargs: Unpack[CreateUpdatedWorkspaceImageRequestTypeDef]
    ) -> CreateUpdatedWorkspaceImageResultTypeDef:
        """
        Creates a new updated WorkSpace image based on the specified source image.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/create_updated_workspace_image.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#create_updated_workspace_image)
        """

    def create_workspace_bundle(
        self, **kwargs: Unpack[CreateWorkspaceBundleRequestTypeDef]
    ) -> CreateWorkspaceBundleResultTypeDef:
        """
        Creates the specified WorkSpace bundle.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/create_workspace_bundle.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#create_workspace_bundle)
        """

    def create_workspace_enforced_policy(
        self, **kwargs: Unpack[CreateWorkspaceEnforcedPolicyRequestTypeDef]
    ) -> CreateWorkspaceEnforcedPolicyResultTypeDef:
        """
        Creates a WorkSpace-enforced policy, which the WorkSpace applies.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/create_workspace_enforced_policy.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#create_workspace_enforced_policy)
        """

    def create_workspace_image(
        self, **kwargs: Unpack[CreateWorkspaceImageRequestTypeDef]
    ) -> CreateWorkspaceImageResultTypeDef:
        """
        Creates a new WorkSpace image from an existing WorkSpace.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/create_workspace_image.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#create_workspace_image)
        """

    def create_workspaces(
        self, **kwargs: Unpack[CreateWorkspacesRequestTypeDef]
    ) -> CreateWorkspacesResultTypeDef:
        """
        Creates one or more WorkSpaces.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/create_workspaces.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#create_workspaces)
        """

    def create_workspaces_pool(
        self, **kwargs: Unpack[CreateWorkspacesPoolRequestTypeDef]
    ) -> CreateWorkspacesPoolResultTypeDef:
        """
        End of support notice: On December 31, 2027, Amazon Web Services will end
        support for Amazon WorkSpaces Pools.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/create_workspaces_pool.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#create_workspaces_pool)
        """

    def delete_account_link_invitation(
        self, **kwargs: Unpack[DeleteAccountLinkInvitationRequestTypeDef]
    ) -> DeleteAccountLinkInvitationResultTypeDef:
        """
        Deletes the account link invitation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/delete_account_link_invitation.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#delete_account_link_invitation)
        """

    def delete_agent_enforced_policy(
        self, **kwargs: Unpack[DeleteAgentEnforcedPolicyRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Deletes an agent-enforced policy that you created.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/delete_agent_enforced_policy.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#delete_agent_enforced_policy)
        """

    def delete_agentic_context(
        self, **kwargs: Unpack[DeleteAgenticContextRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Deletes an agentic context.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/delete_agentic_context.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#delete_agentic_context)
        """

    def delete_agentic_persona_configuration(
        self, **kwargs: Unpack[DeleteAgenticPersonaConfigurationRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Deletes an agentic persona configuration.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/delete_agentic_persona_configuration.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#delete_agentic_persona_configuration)
        """

    def delete_client_branding(
        self, **kwargs: Unpack[DeleteClientBrandingRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Deletes customized client branding.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/delete_client_branding.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#delete_client_branding)
        """

    def delete_connect_client_add_in(
        self, **kwargs: Unpack[DeleteConnectClientAddInRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Deletes a client-add-in for Connect Customer that is configured within a
        directory.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/delete_connect_client_add_in.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#delete_connect_client_add_in)
        """

    def delete_connection_alias(
        self, **kwargs: Unpack[DeleteConnectionAliasRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Deletes the specified connection alias.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/delete_connection_alias.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#delete_connection_alias)
        """

    def delete_ip_group(self, **kwargs: Unpack[DeleteIpGroupRequestTypeDef]) -> dict[str, Any]:
        """
        Deletes the specified IP access control group.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/delete_ip_group.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#delete_ip_group)
        """

    def delete_tags(self, **kwargs: Unpack[DeleteTagsRequestTypeDef]) -> dict[str, Any]:
        """
        Deletes the specified tags from the specified WorkSpaces resource.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/delete_tags.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#delete_tags)
        """

    def delete_workspace_bundle(
        self, **kwargs: Unpack[DeleteWorkspaceBundleRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Deletes the specified WorkSpace bundle.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/delete_workspace_bundle.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#delete_workspace_bundle)
        """

    def delete_workspace_enforced_policy(
        self, **kwargs: Unpack[DeleteWorkspaceEnforcedPolicyRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Deletes a WorkSpace-enforced policy that you created.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/delete_workspace_enforced_policy.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#delete_workspace_enforced_policy)
        """

    def delete_workspace_image(
        self, **kwargs: Unpack[DeleteWorkspaceImageRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Deletes the specified image from your account.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/delete_workspace_image.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#delete_workspace_image)
        """

    def deploy_workspace_applications(
        self, **kwargs: Unpack[DeployWorkspaceApplicationsRequestTypeDef]
    ) -> DeployWorkspaceApplicationsResultTypeDef:
        """
        Deploys associated applications to the specified WorkSpace.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/deploy_workspace_applications.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#deploy_workspace_applications)
        """

    def deregister_workspace_directory(
        self, **kwargs: Unpack[DeregisterWorkspaceDirectoryRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Deregisters the specified directory.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/deregister_workspace_directory.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#deregister_workspace_directory)
        """

    def describe_account(self) -> DescribeAccountResultTypeDef:
        """
        Retrieves a list that describes the configuration of Bring Your Own License
        (BYOL) for the specified account.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/describe_account.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#describe_account)
        """

    def describe_account_modifications(
        self, **kwargs: Unpack[DescribeAccountModificationsRequestTypeDef]
    ) -> DescribeAccountModificationsResultTypeDef:
        """
        Retrieves a list that describes modifications to the configuration of Bring
        Your Own License (BYOL) for the specified account.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/describe_account_modifications.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#describe_account_modifications)
        """

    def describe_application_associations(
        self, **kwargs: Unpack[DescribeApplicationAssociationsRequestTypeDef]
    ) -> DescribeApplicationAssociationsResultTypeDef:
        """
        Describes the associations between the application and the specified associated
        resources.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/describe_application_associations.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#describe_application_associations)
        """

    def describe_applications(
        self, **kwargs: Unpack[DescribeApplicationsRequestTypeDef]
    ) -> DescribeApplicationsResultTypeDef:
        """
        Describes the specified applications by filtering based on their compute types,
        license availability, operating systems, and owners.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/describe_applications.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#describe_applications)
        """

    def describe_bundle_associations(
        self, **kwargs: Unpack[DescribeBundleAssociationsRequestTypeDef]
    ) -> DescribeBundleAssociationsResultTypeDef:
        """
        Describes the associations between the applications and the specified bundle.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/describe_bundle_associations.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#describe_bundle_associations)
        """

    def describe_client_branding(
        self, **kwargs: Unpack[DescribeClientBrandingRequestTypeDef]
    ) -> DescribeClientBrandingResultTypeDef:
        """
        Describes the specified client branding.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/describe_client_branding.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#describe_client_branding)
        """

    def describe_client_properties(
        self, **kwargs: Unpack[DescribeClientPropertiesRequestTypeDef]
    ) -> DescribeClientPropertiesResultTypeDef:
        """
        Retrieves a list that describes one or more specified Amazon WorkSpaces clients.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/describe_client_properties.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#describe_client_properties)
        """

    def describe_connect_client_add_ins(
        self, **kwargs: Unpack[DescribeConnectClientAddInsRequestTypeDef]
    ) -> DescribeConnectClientAddInsResultTypeDef:
        """
        Retrieves a list of Connect Customer client add-ins that have been created.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/describe_connect_client_add_ins.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#describe_connect_client_add_ins)
        """

    def describe_connection_alias_permissions(
        self, **kwargs: Unpack[DescribeConnectionAliasPermissionsRequestTypeDef]
    ) -> DescribeConnectionAliasPermissionsResultTypeDef:
        """
        Describes the permissions that the owner of a connection alias has granted to
        another Amazon Web Services account for the specified connection alias.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/describe_connection_alias_permissions.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#describe_connection_alias_permissions)
        """

    def describe_connection_aliases(
        self, **kwargs: Unpack[DescribeConnectionAliasesRequestTypeDef]
    ) -> DescribeConnectionAliasesResultTypeDef:
        """
        Retrieves a list that describes the connection aliases used for cross-Region
        redirection.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/describe_connection_aliases.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#describe_connection_aliases)
        """

    def describe_custom_workspace_image_import(
        self, **kwargs: Unpack[DescribeCustomWorkspaceImageImportRequestTypeDef]
    ) -> DescribeCustomWorkspaceImageImportResultTypeDef:
        """
        Retrieves information about a WorkSpace BYOL image being imported via
        ImportCustomWorkspaceImage.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/describe_custom_workspace_image_import.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#describe_custom_workspace_image_import)
        """

    def describe_image_associations(
        self, **kwargs: Unpack[DescribeImageAssociationsRequestTypeDef]
    ) -> DescribeImageAssociationsResultTypeDef:
        """
        Describes the associations between the applications and the specified image.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/describe_image_associations.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#describe_image_associations)
        """

    def describe_ip_groups(
        self, **kwargs: Unpack[DescribeIpGroupsRequestTypeDef]
    ) -> DescribeIpGroupsResultTypeDef:
        """
        Describes one or more of your IP access control groups.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/describe_ip_groups.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#describe_ip_groups)
        """

    def describe_tags(
        self, **kwargs: Unpack[DescribeTagsRequestTypeDef]
    ) -> DescribeTagsResultTypeDef:
        """
        Describes the specified tags for the specified WorkSpaces resource.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/describe_tags.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#describe_tags)
        """

    def describe_workspace_associations(
        self, **kwargs: Unpack[DescribeWorkspaceAssociationsRequestTypeDef]
    ) -> DescribeWorkspaceAssociationsResultTypeDef:
        """
        Describes the associations betweens applications and the specified WorkSpace.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/describe_workspace_associations.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#describe_workspace_associations)
        """

    def describe_workspace_bundles(
        self, **kwargs: Unpack[DescribeWorkspaceBundlesRequestTypeDef]
    ) -> DescribeWorkspaceBundlesResultTypeDef:
        """
        Retrieves a list that describes the available WorkSpace bundles.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/describe_workspace_bundles.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#describe_workspace_bundles)
        """

    def describe_workspace_directories(
        self, **kwargs: Unpack[DescribeWorkspaceDirectoriesRequestTypeDef]
    ) -> DescribeWorkspaceDirectoriesResultTypeDef:
        """
        Describes the available directories that are registered with Amazon WorkSpaces.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/describe_workspace_directories.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#describe_workspace_directories)
        """

    def describe_workspace_image_permissions(
        self, **kwargs: Unpack[DescribeWorkspaceImagePermissionsRequestTypeDef]
    ) -> DescribeWorkspaceImagePermissionsResultTypeDef:
        """
        Describes the permissions that the owner of an image has granted to other
        Amazon Web Services accounts for an image.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/describe_workspace_image_permissions.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#describe_workspace_image_permissions)
        """

    def describe_workspace_images(
        self, **kwargs: Unpack[DescribeWorkspaceImagesRequestTypeDef]
    ) -> DescribeWorkspaceImagesResultTypeDef:
        """
        Retrieves a list that describes one or more specified images, if the image
        identifiers are provided.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/describe_workspace_images.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#describe_workspace_images)
        """

    def describe_workspace_snapshots(
        self, **kwargs: Unpack[DescribeWorkspaceSnapshotsRequestTypeDef]
    ) -> DescribeWorkspaceSnapshotsResultTypeDef:
        """
        Describes the snapshots for the specified WorkSpace.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/describe_workspace_snapshots.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#describe_workspace_snapshots)
        """

    def describe_workspaces(
        self, **kwargs: Unpack[DescribeWorkspacesRequestTypeDef]
    ) -> DescribeWorkspacesResultTypeDef:
        """
        Describes the specified WorkSpaces.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/describe_workspaces.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#describe_workspaces)
        """

    def describe_workspaces_connection_status(
        self, **kwargs: Unpack[DescribeWorkspacesConnectionStatusRequestTypeDef]
    ) -> DescribeWorkspacesConnectionStatusResultTypeDef:
        """
        Describes the connection status of the specified WorkSpaces.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/describe_workspaces_connection_status.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#describe_workspaces_connection_status)
        """

    def describe_workspaces_pool_sessions(
        self, **kwargs: Unpack[DescribeWorkspacesPoolSessionsRequestTypeDef]
    ) -> DescribeWorkspacesPoolSessionsResultTypeDef:
        """
        End of support notice: On December 31, 2027, Amazon Web Services will end
        support for Amazon WorkSpaces Pools.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/describe_workspaces_pool_sessions.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#describe_workspaces_pool_sessions)
        """

    def describe_workspaces_pools(
        self, **kwargs: Unpack[DescribeWorkspacesPoolsRequestTypeDef]
    ) -> DescribeWorkspacesPoolsResultTypeDef:
        """
        End of support notice: On December 31, 2027, Amazon Web Services will end
        support for Amazon WorkSpaces Pools.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/describe_workspaces_pools.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#describe_workspaces_pools)
        """

    def disassociate_account_models(
        self, **kwargs: Unpack[DisassociateAccountModelsRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Removes models from your account's model list.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/disassociate_account_models.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#disassociate_account_models)
        """

    def disassociate_connection_alias(
        self, **kwargs: Unpack[DisassociateConnectionAliasRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Disassociates a connection alias from a directory.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/disassociate_connection_alias.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#disassociate_connection_alias)
        """

    def disassociate_ip_groups(
        self, **kwargs: Unpack[DisassociateIpGroupsRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Disassociates the specified IP access control group from the specified
        directory.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/disassociate_ip_groups.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#disassociate_ip_groups)
        """

    def disassociate_workspace_agentic_connectors(
        self, **kwargs: Unpack[DisassociateWorkspaceAgenticConnectorsRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Disassociates agentic connectors from the specified WorkSpace.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/disassociate_workspace_agentic_connectors.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#disassociate_workspace_agentic_connectors)
        """

    def disassociate_workspace_agentic_contexts(
        self, **kwargs: Unpack[DisassociateWorkspaceAgenticContextsRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Disassociates agentic contexts from the specified WorkSpace.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/disassociate_workspace_agentic_contexts.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#disassociate_workspace_agentic_contexts)
        """

    def disassociate_workspace_application(
        self, **kwargs: Unpack[DisassociateWorkspaceApplicationRequestTypeDef]
    ) -> DisassociateWorkspaceApplicationResultTypeDef:
        """
        Disassociates the specified application from a WorkSpace.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/disassociate_workspace_application.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#disassociate_workspace_application)
        """

    def disassociate_workspace_models(
        self, **kwargs: Unpack[DisassociateWorkspaceModelsRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Disassociates models from the specified WorkSpace.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/disassociate_workspace_models.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#disassociate_workspace_models)
        """

    def get_account_link(
        self, **kwargs: Unpack[GetAccountLinkRequestTypeDef]
    ) -> GetAccountLinkResultTypeDef:
        """
        Retrieves account link information.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/get_account_link.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#get_account_link)
        """

    def get_agentic_account_setup(self) -> GetAgenticAccountSetupResultTypeDef:
        """
        Describes the agentic setup of your account in the current Region.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/get_agentic_account_setup.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#get_agentic_account_setup)
        """

    def get_agentic_context(
        self, **kwargs: Unpack[GetAgenticContextRequestTypeDef]
    ) -> GetAgenticContextResultTypeDef:
        """
        Describes an agentic context, including its body.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/get_agentic_context.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#get_agentic_context)
        """

    def get_agentic_workspace_configuration(
        self, **kwargs: Unpack[GetAgenticWorkspaceConfigurationRequestTypeDef]
    ) -> GetAgenticWorkspaceConfigurationResultTypeDef:
        """
        Describes the agentic configuration of the specified WorkSpace, including its
        models, agent runtime, connectors, contexts, enforced policies, and agent
        health.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/get_agentic_workspace_configuration.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#get_agentic_workspace_configuration)
        """

    def import_client_branding(
        self, **kwargs: Unpack[ImportClientBrandingRequestTypeDef]
    ) -> ImportClientBrandingResultTypeDef:
        """
        Imports client branding.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/import_client_branding.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#import_client_branding)
        """

    def import_custom_workspace_image(
        self, **kwargs: Unpack[ImportCustomWorkspaceImageRequestTypeDef]
    ) -> ImportCustomWorkspaceImageResultTypeDef:
        """
        Imports the specified Windows 10 or 11 Bring Your Own License (BYOL) image into
        Amazon WorkSpaces using EC2 Image Builder.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/import_custom_workspace_image.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#import_custom_workspace_image)
        """

    def import_workspace_image(
        self, **kwargs: Unpack[ImportWorkspaceImageRequestTypeDef]
    ) -> ImportWorkspaceImageResultTypeDef:
        """
        Imports the specified Windows 10 or 11 Bring Your Own License (BYOL) image into
        Amazon WorkSpaces.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/import_workspace_image.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#import_workspace_image)
        """

    def list_account_links(
        self, **kwargs: Unpack[ListAccountLinksRequestTypeDef]
    ) -> ListAccountLinksResultTypeDef:
        """
        Lists all account links.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/list_account_links.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#list_account_links)
        """

    def list_account_models(
        self, **kwargs: Unpack[ListAccountModelsRequestTypeDef]
    ) -> ListAccountModelsResultTypeDef:
        """
        Lists the models on your account's model list, sorted by model ID.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/list_account_models.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#list_account_models)
        """

    def list_agent_enforced_policies(
        self, **kwargs: Unpack[ListAgentEnforcedPoliciesRequestTypeDef]
    ) -> ListAgentEnforcedPoliciesResultTypeDef:
        """
        Lists the agent-enforced policies that you can use, including policies that
        Amazon owns.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/list_agent_enforced_policies.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#list_agent_enforced_policies)
        """

    def list_agentic_connectors(
        self, **kwargs: Unpack[ListAgenticConnectorsRequestTypeDef]
    ) -> ListAgenticConnectorsResultTypeDef:
        """
        Lists the agentic connectors available to your account, with their activation
        status.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/list_agentic_connectors.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#list_agentic_connectors)
        """

    def list_agentic_contexts(
        self, **kwargs: Unpack[ListAgenticContextsRequestTypeDef]
    ) -> ListAgenticContextsResultTypeDef:
        """
        Lists the agentic contexts in your account.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/list_agentic_contexts.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#list_agentic_contexts)
        """

    def list_agentic_persona_configurations(
        self, **kwargs: Unpack[ListAgenticPersonaConfigurationsRequestTypeDef]
    ) -> ListAgenticPersonaConfigurationsResultTypeDef:
        """
        Lists the agentic persona configurations in your account.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/list_agentic_persona_configurations.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#list_agentic_persona_configurations)
        """

    def list_available_management_cidr_ranges(
        self, **kwargs: Unpack[ListAvailableManagementCidrRangesRequestTypeDef]
    ) -> ListAvailableManagementCidrRangesResultTypeDef:
        """
        Retrieves a list of IP address ranges, specified as IPv4 CIDR blocks, that you
        can use for the network management interface when you enable Bring Your Own
        License (BYOL).

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/list_available_management_cidr_ranges.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#list_available_management_cidr_ranges)
        """

    def list_supported_models(
        self, **kwargs: Unpack[ListSupportedModelsRequestTypeDef]
    ) -> ListSupportedModelsResultTypeDef:
        """
        Lists the models that you can add to your account's model list, sorted by model
        ID.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/list_supported_models.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#list_supported_models)
        """

    def list_workspace_enforced_policies(
        self, **kwargs: Unpack[ListWorkspaceEnforcedPoliciesRequestTypeDef]
    ) -> ListWorkspaceEnforcedPoliciesResultTypeDef:
        """
        Lists the WorkSpace-enforced policies that you can use, including policies that
        Amazon owns.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/list_workspace_enforced_policies.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#list_workspace_enforced_policies)
        """

    def migrate_workspace(
        self, **kwargs: Unpack[MigrateWorkspaceRequestTypeDef]
    ) -> MigrateWorkspaceResultTypeDef:
        """
        Migrates a WorkSpace from one operating system or bundle type to another, while
        retaining the data on the user volume.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/migrate_workspace.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#migrate_workspace)
        """

    def modify_account(
        self, **kwargs: Unpack[ModifyAccountRequestTypeDef]
    ) -> ModifyAccountResultTypeDef:
        """
        Modifies the configuration of Bring Your Own License (BYOL) for the specified
        account.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/modify_account.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#modify_account)
        """

    def modify_certificate_based_auth_properties(
        self, **kwargs: Unpack[ModifyCertificateBasedAuthPropertiesRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Modifies the properties of the certificate-based authentication you want to use
        with your WorkSpaces.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/modify_certificate_based_auth_properties.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#modify_certificate_based_auth_properties)
        """

    def modify_client_properties(
        self, **kwargs: Unpack[ModifyClientPropertiesRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Modifies the properties of the specified Amazon WorkSpaces clients.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/modify_client_properties.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#modify_client_properties)
        """

    def modify_endpoint_encryption_mode(
        self, **kwargs: Unpack[ModifyEndpointEncryptionModeRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Modifies the endpoint encryption mode that allows you to configure the
        specified directory between Standard TLS and FIPS 140-2 validated mode.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/modify_endpoint_encryption_mode.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#modify_endpoint_encryption_mode)
        """

    def modify_saml_properties(
        self, **kwargs: Unpack[ModifySamlPropertiesRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Modifies multiple properties related to SAML 2.0 authentication, including the
        enablement status, user access URL, and relay state parameter name that are
        used for configuring federation with an SAML 2.0 identity provider.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/modify_saml_properties.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#modify_saml_properties)
        """

    def modify_selfservice_permissions(
        self, **kwargs: Unpack[ModifySelfservicePermissionsRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Modifies the self-service WorkSpace management capabilities for your users.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/modify_selfservice_permissions.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#modify_selfservice_permissions)
        """

    def modify_streaming_properties(
        self, **kwargs: Unpack[ModifyStreamingPropertiesRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Modifies the specified streaming properties.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/modify_streaming_properties.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#modify_streaming_properties)
        """

    def modify_workspace_access_properties(
        self, **kwargs: Unpack[ModifyWorkspaceAccessPropertiesRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Specifies which devices and operating systems users can use to access their
        WorkSpaces.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/modify_workspace_access_properties.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#modify_workspace_access_properties)
        """

    def modify_workspace_creation_properties(
        self, **kwargs: Unpack[ModifyWorkspaceCreationPropertiesRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Modify the default properties used to create WorkSpaces.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/modify_workspace_creation_properties.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#modify_workspace_creation_properties)
        """

    def modify_workspace_iam_properties(
        self, **kwargs: Unpack[ModifyWorkspaceIamPropertiesRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Modifies the IAM role associated with a WorkSpace or with a WorkSpace directory.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/modify_workspace_iam_properties.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#modify_workspace_iam_properties)
        """

    def modify_workspace_properties(
        self, **kwargs: Unpack[ModifyWorkspacePropertiesRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Modifies the specified WorkSpace properties.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/modify_workspace_properties.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#modify_workspace_properties)
        """

    def modify_workspace_state(
        self, **kwargs: Unpack[ModifyWorkspaceStateRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Sets the state of the specified WorkSpace.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/modify_workspace_state.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#modify_workspace_state)
        """

    def reboot_workspaces(
        self, **kwargs: Unpack[RebootWorkspacesRequestTypeDef]
    ) -> RebootWorkspacesResultTypeDef:
        """
        Reboots the specified WorkSpaces.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/reboot_workspaces.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#reboot_workspaces)
        """

    def rebuild_workspaces(
        self, **kwargs: Unpack[RebuildWorkspacesRequestTypeDef]
    ) -> RebuildWorkspacesResultTypeDef:
        """
        Rebuilds the specified WorkSpace.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/rebuild_workspaces.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#rebuild_workspaces)
        """

    def register_workspace_directory(
        self, **kwargs: Unpack[RegisterWorkspaceDirectoryRequestTypeDef]
    ) -> RegisterWorkspaceDirectoryResultTypeDef:
        """
        Registers the specified directory.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/register_workspace_directory.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#register_workspace_directory)
        """

    def reject_account_link_invitation(
        self, **kwargs: Unpack[RejectAccountLinkInvitationRequestTypeDef]
    ) -> RejectAccountLinkInvitationResultTypeDef:
        """
        Rejects the account link invitation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/reject_account_link_invitation.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#reject_account_link_invitation)
        """

    def restore_workspace(self, **kwargs: Unpack[RestoreWorkspaceRequestTypeDef]) -> dict[str, Any]:
        """
        Restores the specified WorkSpace to its last known healthy state.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/restore_workspace.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#restore_workspace)
        """

    def revoke_ip_rules(self, **kwargs: Unpack[RevokeIpRulesRequestTypeDef]) -> dict[str, Any]:
        """
        Removes one or more rules from the specified IP access control group.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/revoke_ip_rules.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#revoke_ip_rules)
        """

    def start_agentic_account_setup(
        self, **kwargs: Unpack[StartAgenticAccountSetupRequestTypeDef]
    ) -> StartAgenticAccountSetupResultTypeDef:
        """
        Starts setting up Agentic WorkSpaces for your account in the current Region.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/start_agentic_account_setup.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#start_agentic_account_setup)
        """

    def start_workspaces(
        self, **kwargs: Unpack[StartWorkspacesRequestTypeDef]
    ) -> StartWorkspacesResultTypeDef:
        """
        Starts the specified WorkSpaces.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/start_workspaces.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#start_workspaces)
        """

    def start_workspaces_pool(
        self, **kwargs: Unpack[StartWorkspacesPoolRequestTypeDef]
    ) -> dict[str, Any]:
        """
        End of support notice: On December 31, 2027, Amazon Web Services will end
        support for Amazon WorkSpaces Pools.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/start_workspaces_pool.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#start_workspaces_pool)
        """

    def stop_workspaces(
        self, **kwargs: Unpack[StopWorkspacesRequestTypeDef]
    ) -> StopWorkspacesResultTypeDef:
        """
        Stops the specified WorkSpaces.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/stop_workspaces.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#stop_workspaces)
        """

    def stop_workspaces_pool(
        self, **kwargs: Unpack[StopWorkspacesPoolRequestTypeDef]
    ) -> dict[str, Any]:
        """
        End of support notice: On December 31, 2027, Amazon Web Services will end
        support for Amazon WorkSpaces Pools.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/stop_workspaces_pool.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#stop_workspaces_pool)
        """

    def terminate_workspaces(
        self, **kwargs: Unpack[TerminateWorkspacesRequestTypeDef]
    ) -> TerminateWorkspacesResultTypeDef:
        """
        Terminates the specified WorkSpaces.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/terminate_workspaces.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#terminate_workspaces)
        """

    def terminate_workspaces_pool(
        self, **kwargs: Unpack[TerminateWorkspacesPoolRequestTypeDef]
    ) -> dict[str, Any]:
        """
        End of support notice: On December 31, 2027, Amazon Web Services will end
        support for Amazon WorkSpaces Pools.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/terminate_workspaces_pool.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#terminate_workspaces_pool)
        """

    def terminate_workspaces_pool_session(
        self, **kwargs: Unpack[TerminateWorkspacesPoolSessionRequestTypeDef]
    ) -> dict[str, Any]:
        """
        End of support notice: On December 31, 2027, Amazon Web Services will end
        support for Amazon WorkSpaces Pools.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/terminate_workspaces_pool_session.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#terminate_workspaces_pool_session)
        """

    def update_agentic_connector_activation_status(
        self, **kwargs: Unpack[UpdateAgenticConnectorActivationStatusRequestTypeDef]
    ) -> UpdateAgenticConnectorActivationStatusResultTypeDef:
        """
        Activates or deactivates an agentic connector for your account.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/update_agentic_connector_activation_status.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#update_agentic_connector_activation_status)
        """

    def update_connect_client_add_in(
        self, **kwargs: Unpack[UpdateConnectClientAddInRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Updates a Connect Customer client add-in.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/update_connect_client_add_in.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#update_connect_client_add_in)
        """

    def update_connection_alias_permission(
        self, **kwargs: Unpack[UpdateConnectionAliasPermissionRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Shares or unshares a connection alias with one account by specifying whether
        that account has permission to associate the connection alias with a directory.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/update_connection_alias_permission.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#update_connection_alias_permission)
        """

    def update_rules_of_ip_group(
        self, **kwargs: Unpack[UpdateRulesOfIpGroupRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Replaces the current rules of the specified IP access control group with the
        specified rules.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/update_rules_of_ip_group.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#update_rules_of_ip_group)
        """

    def update_workspace_bundle(
        self, **kwargs: Unpack[UpdateWorkspaceBundleRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Updates a WorkSpace bundle with a new image.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/update_workspace_bundle.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#update_workspace_bundle)
        """

    def update_workspace_image_permission(
        self, **kwargs: Unpack[UpdateWorkspaceImagePermissionRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Shares or unshares an image with one account in the same Amazon Web Services
        Region by specifying whether that account has permission to copy the image.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/update_workspace_image_permission.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#update_workspace_image_permission)
        """

    def update_workspaces_pool(
        self, **kwargs: Unpack[UpdateWorkspacesPoolRequestTypeDef]
    ) -> UpdateWorkspacesPoolResultTypeDef:
        """
        End of support notice: On December 31, 2027, Amazon Web Services will end
        support for Amazon WorkSpaces Pools.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/update_workspaces_pool.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#update_workspaces_pool)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["describe_account_modifications"]
    ) -> DescribeAccountModificationsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["describe_ip_groups"]
    ) -> DescribeIpGroupsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["describe_workspace_bundles"]
    ) -> DescribeWorkspaceBundlesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["describe_workspace_directories"]
    ) -> DescribeWorkspaceDirectoriesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["describe_workspace_images"]
    ) -> DescribeWorkspaceImagesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["describe_workspaces_connection_status"]
    ) -> DescribeWorkspacesConnectionStatusPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["describe_workspaces"]
    ) -> DescribeWorkspacesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_account_links"]
    ) -> ListAccountLinksPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_account_models"]
    ) -> ListAccountModelsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_agent_enforced_policies"]
    ) -> ListAgentEnforcedPoliciesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_agentic_connectors"]
    ) -> ListAgenticConnectorsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_agentic_contexts"]
    ) -> ListAgenticContextsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_agentic_persona_configurations"]
    ) -> ListAgenticPersonaConfigurationsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_available_management_cidr_ranges"]
    ) -> ListAvailableManagementCidrRangesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_supported_models"]
    ) -> ListSupportedModelsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_workspace_enforced_policies"]
    ) -> ListWorkspaceEnforcedPoliciesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/client/#get_paginator)
        """
