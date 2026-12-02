"""
Type annotations for amplifygen3 service Client.

[Documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from boto3.session import Session
    from types_boto3_amplifygen3.client import AmplifyGen3Client

    session = Session()
    client: AmplifyGen3Client = session.client("amplifygen3")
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
    GetEnvironmentsForNetworkConnectorPaginator,
    ListAccessControlsPaginator,
    ListAliasesPaginator,
    ListApiKeysPaginator,
    ListAppsPaginator,
    ListBranchesPaginator,
    ListDeploymentsForAppPaginator,
    ListDeploymentsForEnvironmentPaginator,
    ListDomainAssociationsForAccountPaginator,
    ListDomainAssociationsForAppPaginator,
    ListEnvironmentsPaginator,
    ListEnvironmentVariablesPaginator,
    ListGitBranchesPaginator,
    ListGitConnectionsPaginator,
    ListIntegrationConfigurationsPaginator,
    ListIntegrationConnectionsPaginator,
    ListIntegrationTypesPaginator,
    ListNetworkConnectorsPaginator,
    ListPlanViolationsPaginator,
    ListRepositoriesPaginator,
    ListSourceUploadsPaginator,
)
from .type_defs import (
    AcceptForkPullRequestDeploymentRequestTypeDef,
    AcceptForkPullRequestDeploymentResponseTypeDef,
    CancelGradualRolloutRequestTypeDef,
    CreateAppRequestTypeDef,
    CreateAppResponseTypeDef,
    CreateDeploymentRequestTypeDef,
    CreateDeploymentResponseTypeDef,
    CreateDomainAssociationRequestTypeDef,
    CreateDomainAssociationResponseTypeDef,
    CreateEnvironmentRequestTypeDef,
    CreateEnvironmentResponseTypeDef,
    CreateIntegrationConfigurationRequestTypeDef,
    CreateIntegrationConfigurationResponseTypeDef,
    CreateIntegrationConnectionRequestTypeDef,
    CreateIntegrationConnectionResponseTypeDef,
    CreateNetworkConnectorRequestTypeDef,
    CreateNetworkConnectorResponseTypeDef,
    CreateSourceUploadRequestTypeDef,
    CreateSourceUploadResponseTypeDef,
    DeleteAliasRequestTypeDef,
    DeleteAppRequestTypeDef,
    DeleteBackendFromAppRequestTypeDef,
    DeleteBranchRequestTypeDef,
    DeleteDeploymentRequestTypeDef,
    DeleteDomainAssociationRequestTypeDef,
    DeleteDomainAssociationResponseTypeDef,
    DeleteEnvironmentRequestTypeDef,
    DeleteEnvironmentVariablesRequestTypeDef,
    DeleteGitConnectionRequestTypeDef,
    DeleteIdentityProviderConfigRequestTypeDef,
    DeleteIntegrationConfigurationRequestTypeDef,
    DeleteIntegrationConnectionRequestTypeDef,
    DeleteNetworkConnectorRequestTypeDef,
    DeleteNetworkConnectorResponseTypeDef,
    DeleteSourceUploadRequestTypeDef,
    DisableAccessControlRequestTypeDef,
    EmptyResponseMetadataTypeDef,
    EnableAccessControlRequestTypeDef,
    EnableAccessControlResponseTypeDef,
    GetAccessControlRequestTypeDef,
    GetAccessControlResponseTypeDef,
    GetAliasRequestTypeDef,
    GetAliasResponseTypeDef,
    GetApiKeyRequestTypeDef,
    GetApiKeyResponseTypeDef,
    GetAppRequestTypeDef,
    GetAppResponseTypeDef,
    GetBranchRequestTypeDef,
    GetBranchResponseTypeDef,
    GetDeploymentRequestTypeDef,
    GetDeploymentResponseTypeDef,
    GetDomainAssociationRequestTypeDef,
    GetDomainAssociationResponseTypeDef,
    GetDomainConnectUrlRequestTypeDef,
    GetDomainConnectUrlResponseTypeDef,
    GetEnvironmentRequestTypeDef,
    GetEnvironmentResponseTypeDef,
    GetEnvironmentsForNetworkConnectorRequestTypeDef,
    GetEnvironmentsForNetworkConnectorResponseTypeDef,
    GetFileRequestTypeDef,
    GetFileResponseTypeDef,
    GetFolderRequestTypeDef,
    GetFolderResponseTypeDef,
    GetIdentityProviderConfigRequestTypeDef,
    GetIdentityProviderConfigResponseTypeDef,
    GetIntegrationConfigurationRequestTypeDef,
    GetIntegrationConfigurationResponseTypeDef,
    GetIntegrationConnectionRequestTypeDef,
    GetIntegrationConnectionResponseTypeDef,
    GetNetworkConnectorRequestTypeDef,
    GetNetworkConnectorResponseTypeDef,
    GetRestoreWindowRequestTypeDef,
    GetRestoreWindowResponseTypeDef,
    GetSourceUploadRequestTypeDef,
    GetSourceUploadResponseTypeDef,
    ListAccessControlsRequestTypeDef,
    ListAccessControlsResponseTypeDef,
    ListAliasesRequestTypeDef,
    ListAliasesResponseTypeDef,
    ListApiKeysRequestTypeDef,
    ListApiKeysResponseTypeDef,
    ListAppsRequestTypeDef,
    ListAppsResponseTypeDef,
    ListBranchesRequestTypeDef,
    ListBranchesResponseTypeDef,
    ListDeploymentsForAppRequestTypeDef,
    ListDeploymentsForAppResponseTypeDef,
    ListDeploymentsForEnvironmentRequestTypeDef,
    ListDeploymentsForEnvironmentResponseTypeDef,
    ListDomainAssociationsForAccountRequestTypeDef,
    ListDomainAssociationsForAccountResponseTypeDef,
    ListDomainAssociationsForAppRequestTypeDef,
    ListDomainAssociationsForAppResponseTypeDef,
    ListEnvironmentsRequestTypeDef,
    ListEnvironmentsResponseTypeDef,
    ListEnvironmentVariablesRequestTypeDef,
    ListEnvironmentVariablesResponseTypeDef,
    ListGitBranchesRequestTypeDef,
    ListGitBranchesResponseTypeDef,
    ListGitConnectionsRequestTypeDef,
    ListGitConnectionsResponseTypeDef,
    ListIntegrationConfigurationsRequestTypeDef,
    ListIntegrationConfigurationsResponseTypeDef,
    ListIntegrationConnectionsRequestTypeDef,
    ListIntegrationConnectionsResponseTypeDef,
    ListIntegrationTypesRequestTypeDef,
    ListIntegrationTypesResponseTypeDef,
    ListNetworkConnectorsRequestTypeDef,
    ListNetworkConnectorsResponseTypeDef,
    ListPlanViolationsRequestTypeDef,
    ListPlanViolationsResponseTypeDef,
    ListRepositoriesRequestTypeDef,
    ListRepositoriesResponseTypeDef,
    ListSourceUploadsRequestTypeDef,
    ListSourceUploadsResponseTypeDef,
    ListTagsForResourceRequestTypeDef,
    ListTagsForResourceResponseTypeDef,
    PutEnvironmentVariablesRequestTypeDef,
    PutIdentityProviderConfigRequestTypeDef,
    PutIdentityProviderConfigResponseTypeDef,
    ResetCacheInputTypeDef,
    RestoreBranchRequestTypeDef,
    RestoreBranchResponseTypeDef,
    ResumeBackendRequestTypeDef,
    ResumeBackendResponseTypeDef,
    RevokeApiKeyRequestTypeDef,
    RevokeApiKeyResponseTypeDef,
    RotateIdentityProviderSecretRequestTypeDef,
    StartAuthorizationFlowRequestTypeDef,
    StartAuthorizationFlowResponseTypeDef,
    StartCacheRevalidationInputTypeDef,
    TagResourceRequestTypeDef,
    UntagResourceRequestTypeDef,
    UpdateAccessControlRequestTypeDef,
    UpdateAccessControlResponseTypeDef,
    UpdateAliasRoutingRequestTypeDef,
    UpdateAliasRoutingResponseTypeDef,
    UpdateAppRequestTypeDef,
    UpdateDomainAssociationRequestTypeDef,
    UpdateDomainAssociationResponseTypeDef,
    UpdateEnvironmentRequestTypeDef,
    UpdateIntegrationConfigurationRequestTypeDef,
    UpdateNetworkConnectorRequestTypeDef,
    UpdateNetworkConnectorResponseTypeDef,
)

if sys.version_info >= (3, 12):
    from typing import Literal, Unpack
else:
    from typing_extensions import Literal, Unpack


__all__ = ("AmplifyGen3Client",)


class Exceptions(BaseClientExceptions):
    AccessDeniedException: type[BotocoreClientError]
    ClientError: type[BotocoreClientError]
    ConflictException: type[BotocoreClientError]
    GitConnectionDisconnectedException: type[BotocoreClientError]
    InternalServerException: type[BotocoreClientError]
    ResourceNotFoundException: type[BotocoreClientError]
    RoleNotAssumableException: type[BotocoreClientError]
    ServiceQuotaExceededException: type[BotocoreClientError]
    ThrottlingException: type[BotocoreClientError]
    ValidationException: type[BotocoreClientError]


class AmplifyGen3Client(BaseClient):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3.html#AmplifyGen3.Client)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/)
    """

    meta: ClientMeta

    @property
    def exceptions(self) -> Exceptions:
        """
        AmplifyGen3Client exceptions.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3.html#AmplifyGen3.Client)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#exceptions)
        """

    def can_paginate(self, operation_name: str) -> bool:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/can_paginate.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#can_paginate)
        """

    def generate_presigned_url(
        self,
        ClientMethod: str,
        Params: Mapping[str, Any] = ...,
        ExpiresIn: int = 3600,
        HttpMethod: str = ...,
    ) -> str:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/generate_presigned_url.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#generate_presigned_url)
        """

    def accept_fork_pull_request_deployment(
        self, **kwargs: Unpack[AcceptForkPullRequestDeploymentRequestTypeDef]
    ) -> AcceptForkPullRequestDeploymentResponseTypeDef:
        """
        Accepts a deployment for a specific commit from a forked-repository pull
        request.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/accept_fork_pull_request_deployment.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#accept_fork_pull_request_deployment)
        """

    def cancel_gradual_rollout(
        self, **kwargs: Unpack[CancelGradualRolloutRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Cancels an in-progress gradual rollout for an alias of an environment and
        returns traffic to the previous deployment.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/cancel_gradual_rollout.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#cancel_gradual_rollout)
        """

    def create_app(self, **kwargs: Unpack[CreateAppRequestTypeDef]) -> CreateAppResponseTypeDef:
        """
        Creates a new Amplify Gen 3 app.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/create_app.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#create_app)
        """

    def create_deployment(
        self, **kwargs: Unpack[CreateDeploymentRequestTypeDef]
    ) -> CreateDeploymentResponseTypeDef:
        """
        Creates a deployment for an environment of a Gen 3 app.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/create_deployment.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#create_deployment)
        """

    def create_domain_association(
        self, **kwargs: Unpack[CreateDomainAssociationRequestTypeDef]
    ) -> CreateDomainAssociationResponseTypeDef:
        """
        Creates a domain association that connects a custom domain to a Gen 3 app.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/create_domain_association.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#create_domain_association)
        """

    def create_environment(
        self, **kwargs: Unpack[CreateEnvironmentRequestTypeDef]
    ) -> CreateEnvironmentResponseTypeDef:
        """
        Creates an environment for a Gen 3 app.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/create_environment.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#create_environment)
        """

    def create_integration_configuration(
        self, **kwargs: Unpack[CreateIntegrationConfigurationRequestTypeDef]
    ) -> CreateIntegrationConfigurationResponseTypeDef:
        """
        Creates an integration configuration that makes an external resource available
        to app environments.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/create_integration_configuration.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#create_integration_configuration)
        """

    def create_integration_connection(
        self, **kwargs: Unpack[CreateIntegrationConnectionRequestTypeDef]
    ) -> CreateIntegrationConnectionResponseTypeDef:
        """
        Creates a connection between an integration configuration and an environment.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/create_integration_connection.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#create_integration_connection)
        """

    def create_network_connector(
        self, **kwargs: Unpack[CreateNetworkConnectorRequestTypeDef]
    ) -> CreateNetworkConnectorResponseTypeDef:
        """
        Creates a network connector that provides a Gen 3 app with access to a virtual
        private cloud (VPC).

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/create_network_connector.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#create_network_connector)
        """

    def create_source_upload(
        self, **kwargs: Unpack[CreateSourceUploadRequestTypeDef]
    ) -> CreateSourceUploadResponseTypeDef:
        """
        Creates a source upload and returns a presigned URL for uploading application
        source artifacts from .zip files.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/create_source_upload.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#create_source_upload)
        """

    def delete_alias(self, **kwargs: Unpack[DeleteAliasRequestTypeDef]) -> dict[str, Any]:
        """
        Deletes an alias for an environment of a Gen 3 app.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/delete_alias.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#delete_alias)
        """

    def delete_app(self, **kwargs: Unpack[DeleteAppRequestTypeDef]) -> dict[str, Any]:
        """
        Deletes a Gen 3 app.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/delete_app.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#delete_app)
        """

    def delete_backend_from_app(
        self, **kwargs: Unpack[DeleteBackendFromAppRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Removes the backend from an app.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/delete_backend_from_app.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#delete_backend_from_app)
        """

    def delete_branch(self, **kwargs: Unpack[DeleteBranchRequestTypeDef]) -> dict[str, Any]:
        """
        Deletes a branch of an environment and its data.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/delete_branch.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#delete_branch)
        """

    def delete_deployment(self, **kwargs: Unpack[DeleteDeploymentRequestTypeDef]) -> dict[str, Any]:
        """
        Deletes a deployment for an environment of a Gen 3 app.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/delete_deployment.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#delete_deployment)
        """

    def delete_domain_association(
        self, **kwargs: Unpack[DeleteDomainAssociationRequestTypeDef]
    ) -> DeleteDomainAssociationResponseTypeDef:
        """
        Deletes a domain association for a Gen 3 app.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/delete_domain_association.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#delete_domain_association)
        """

    def delete_environment(
        self, **kwargs: Unpack[DeleteEnvironmentRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Deletes an environment for a Gen 3 app.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/delete_environment.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#delete_environment)
        """

    def delete_environment_variables(
        self, **kwargs: Unpack[DeleteEnvironmentVariablesRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Deletes environment variables for an environment of a Gen 3 app.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/delete_environment_variables.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#delete_environment_variables)
        """

    def delete_git_connection(
        self, **kwargs: Unpack[DeleteGitConnectionRequestTypeDef]
    ) -> EmptyResponseMetadataTypeDef:
        """
        Deletes a Git connection, so that the service can no longer access repositories
        through it.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/delete_git_connection.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#delete_git_connection)
        """

    def delete_identity_provider_config(
        self, **kwargs: Unpack[DeleteIdentityProviderConfigRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Deletes the identity provider configuration for a Gen 3 app.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/delete_identity_provider_config.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#delete_identity_provider_config)
        """

    def delete_integration_configuration(
        self, **kwargs: Unpack[DeleteIntegrationConfigurationRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Deletes an integration configuration.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/delete_integration_configuration.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#delete_integration_configuration)
        """

    def delete_integration_connection(
        self, **kwargs: Unpack[DeleteIntegrationConnectionRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Deletes an integration connection.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/delete_integration_connection.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#delete_integration_connection)
        """

    def delete_network_connector(
        self, **kwargs: Unpack[DeleteNetworkConnectorRequestTypeDef]
    ) -> DeleteNetworkConnectorResponseTypeDef:
        """
        Deletes a network connector.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/delete_network_connector.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#delete_network_connector)
        """

    def delete_source_upload(
        self, **kwargs: Unpack[DeleteSourceUploadRequestTypeDef]
    ) -> EmptyResponseMetadataTypeDef:
        """
        Deletes a source upload.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/delete_source_upload.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#delete_source_upload)
        """

    def disable_access_control(
        self, **kwargs: Unpack[DisableAccessControlRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Disables access control for an environment of a Gen 3 app.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/disable_access_control.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#disable_access_control)
        """

    def enable_access_control(
        self, **kwargs: Unpack[EnableAccessControlRequestTypeDef]
    ) -> EnableAccessControlResponseTypeDef:
        """
        Enables access control for an environment of a Gen 3 app so that only
        authorized users can access it.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/enable_access_control.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#enable_access_control)
        """

    def get_access_control(
        self, **kwargs: Unpack[GetAccessControlRequestTypeDef]
    ) -> GetAccessControlResponseTypeDef:
        """
        Retrieves the access control configuration for an environment of a Gen 3 app.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/get_access_control.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#get_access_control)
        """

    def get_alias(self, **kwargs: Unpack[GetAliasRequestTypeDef]) -> GetAliasResponseTypeDef:
        """
        Retrieves an alias for an environment of a Gen 3 app.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/get_alias.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#get_alias)
        """

    def get_api_key(self, **kwargs: Unpack[GetApiKeyRequestTypeDef]) -> GetApiKeyResponseTypeDef:
        """
        Returns an API key for a branch, including the key value.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/get_api_key.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#get_api_key)
        """

    def get_app(self, **kwargs: Unpack[GetAppRequestTypeDef]) -> GetAppResponseTypeDef:
        """
        Retrieves a Gen 3 app.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/get_app.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#get_app)
        """

    def get_branch(self, **kwargs: Unpack[GetBranchRequestTypeDef]) -> GetBranchResponseTypeDef:
        """
        Returns information about a branch of an environment.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/get_branch.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#get_branch)
        """

    def get_deployment(
        self, **kwargs: Unpack[GetDeploymentRequestTypeDef]
    ) -> GetDeploymentResponseTypeDef:
        """
        Retrieves a deployment for an environment of a Gen 3 app.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/get_deployment.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#get_deployment)
        """

    def get_domain_association(
        self, **kwargs: Unpack[GetDomainAssociationRequestTypeDef]
    ) -> GetDomainAssociationResponseTypeDef:
        """
        Retrieves a domain association for a Gen 3 app.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/get_domain_association.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#get_domain_association)
        """

    def get_domain_connect_url(
        self, **kwargs: Unpack[GetDomainConnectUrlRequestTypeDef]
    ) -> GetDomainConnectUrlResponseTypeDef:
        """
        Retrieves a signed URL you can use to configure DNS for a custom domain through
        a supported registrar.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/get_domain_connect_url.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#get_domain_connect_url)
        """

    def get_environment(
        self, **kwargs: Unpack[GetEnvironmentRequestTypeDef]
    ) -> GetEnvironmentResponseTypeDef:
        """
        Retrieves an environment for a Gen 3 app.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/get_environment.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#get_environment)
        """

    def get_environments_for_network_connector(
        self, **kwargs: Unpack[GetEnvironmentsForNetworkConnectorRequestTypeDef]
    ) -> GetEnvironmentsForNetworkConnectorResponseTypeDef:
        """
        Returns a list of the environments that have a network connector.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/get_environments_for_network_connector.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#get_environments_for_network_connector)
        """

    def get_file(self, **kwargs: Unpack[GetFileRequestTypeDef]) -> GetFileResponseTypeDef:
        """
        Gets the contents of a file from a repository branch.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/get_file.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#get_file)
        """

    def get_folder(self, **kwargs: Unpack[GetFolderRequestTypeDef]) -> GetFolderResponseTypeDef:
        """
        Lists the files and subfolders directly inside a folder of a repository branch.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/get_folder.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#get_folder)
        """

    def get_identity_provider_config(
        self, **kwargs: Unpack[GetIdentityProviderConfigRequestTypeDef]
    ) -> GetIdentityProviderConfigResponseTypeDef:
        """
        Retrieves the identity provider configuration for a Gen 3 app.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/get_identity_provider_config.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#get_identity_provider_config)
        """

    def get_integration_configuration(
        self, **kwargs: Unpack[GetIntegrationConfigurationRequestTypeDef]
    ) -> GetIntegrationConfigurationResponseTypeDef:
        """
        Retrieves an integration configuration.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/get_integration_configuration.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#get_integration_configuration)
        """

    def get_integration_connection(
        self, **kwargs: Unpack[GetIntegrationConnectionRequestTypeDef]
    ) -> GetIntegrationConnectionResponseTypeDef:
        """
        Retrieves an integration connection.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/get_integration_connection.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#get_integration_connection)
        """

    def get_network_connector(
        self, **kwargs: Unpack[GetNetworkConnectorRequestTypeDef]
    ) -> GetNetworkConnectorResponseTypeDef:
        """
        Retrieves a network connector.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/get_network_connector.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#get_network_connector)
        """

    def get_restore_window(
        self, **kwargs: Unpack[GetRestoreWindowRequestTypeDef]
    ) -> GetRestoreWindowResponseTypeDef:
        """
        Returns the point-in-time restore window for the production branch.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/get_restore_window.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#get_restore_window)
        """

    def get_source_upload(
        self, **kwargs: Unpack[GetSourceUploadRequestTypeDef]
    ) -> GetSourceUploadResponseTypeDef:
        """
        Retrieves a source upload.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/get_source_upload.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#get_source_upload)
        """

    def list_access_controls(
        self, **kwargs: Unpack[ListAccessControlsRequestTypeDef]
    ) -> ListAccessControlsResponseTypeDef:
        """
        Returns a list of the access control configurations for a Gen 3 app.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/list_access_controls.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#list_access_controls)
        """

    def list_aliases(
        self, **kwargs: Unpack[ListAliasesRequestTypeDef]
    ) -> ListAliasesResponseTypeDef:
        """
        Returns a list of the aliases for an environment of a Gen 3 app.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/list_aliases.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#list_aliases)
        """

    def list_api_keys(
        self, **kwargs: Unpack[ListApiKeysRequestTypeDef]
    ) -> ListApiKeysResponseTypeDef:
        """
        Returns a list of the API keys for a branch.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/list_api_keys.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#list_api_keys)
        """

    def list_apps(self, **kwargs: Unpack[ListAppsRequestTypeDef]) -> ListAppsResponseTypeDef:
        """
        Returns a list of the existing Gen 3 apps.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/list_apps.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#list_apps)
        """

    def list_branches(
        self, **kwargs: Unpack[ListBranchesRequestTypeDef]
    ) -> ListBranchesResponseTypeDef:
        """
        Returns a list of the branches for an environment.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/list_branches.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#list_branches)
        """

    def list_deployments_for_app(
        self, **kwargs: Unpack[ListDeploymentsForAppRequestTypeDef]
    ) -> ListDeploymentsForAppResponseTypeDef:
        """
        Returns a list of the deployments for a Gen 3 app.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/list_deployments_for_app.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#list_deployments_for_app)
        """

    def list_deployments_for_environment(
        self, **kwargs: Unpack[ListDeploymentsForEnvironmentRequestTypeDef]
    ) -> ListDeploymentsForEnvironmentResponseTypeDef:
        """
        Returns a list of the deployments for an environment of a Gen 3 app.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/list_deployments_for_environment.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#list_deployments_for_environment)
        """

    def list_domain_associations_for_account(
        self, **kwargs: Unpack[ListDomainAssociationsForAccountRequestTypeDef]
    ) -> ListDomainAssociationsForAccountResponseTypeDef:
        """
        Returns a list of the domain associations for all Gen 3 apps in the account.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/list_domain_associations_for_account.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#list_domain_associations_for_account)
        """

    def list_domain_associations_for_app(
        self, **kwargs: Unpack[ListDomainAssociationsForAppRequestTypeDef]
    ) -> ListDomainAssociationsForAppResponseTypeDef:
        """
        Returns a list of the domain associations for a Gen 3 app.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/list_domain_associations_for_app.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#list_domain_associations_for_app)
        """

    def list_environment_variables(
        self, **kwargs: Unpack[ListEnvironmentVariablesRequestTypeDef]
    ) -> ListEnvironmentVariablesResponseTypeDef:
        """
        Returns a list of the environment variables for an environment of a Gen 3 app.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/list_environment_variables.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#list_environment_variables)
        """

    def list_environments(
        self, **kwargs: Unpack[ListEnvironmentsRequestTypeDef]
    ) -> ListEnvironmentsResponseTypeDef:
        """
        Returns a list of the environments for a Gen 3 app.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/list_environments.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#list_environments)
        """

    def list_git_branches(
        self, **kwargs: Unpack[ListGitBranchesRequestTypeDef]
    ) -> ListGitBranchesResponseTypeDef:
        """
        Lists the branches of a repository.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/list_git_branches.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#list_git_branches)
        """

    def list_git_connections(
        self, **kwargs: Unpack[ListGitConnectionsRequestTypeDef]
    ) -> ListGitConnectionsResponseTypeDef:
        """
        Lists the GitHub and GitLab accounts that are connected to your AWS account in
        this Region.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/list_git_connections.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#list_git_connections)
        """

    def list_integration_configurations(
        self, **kwargs: Unpack[ListIntegrationConfigurationsRequestTypeDef]
    ) -> ListIntegrationConfigurationsResponseTypeDef:
        """
        Returns a list of the integration configurations in the account.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/list_integration_configurations.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#list_integration_configurations)
        """

    def list_integration_connections(
        self, **kwargs: Unpack[ListIntegrationConnectionsRequestTypeDef]
    ) -> ListIntegrationConnectionsResponseTypeDef:
        """
        Returns a list of the integration connections.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/list_integration_connections.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#list_integration_connections)
        """

    def list_integration_types(
        self, **kwargs: Unpack[ListIntegrationTypesRequestTypeDef]
    ) -> ListIntegrationTypesResponseTypeDef:
        """
        Returns a list of the available integrations.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/list_integration_types.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#list_integration_types)
        """

    def list_network_connectors(
        self, **kwargs: Unpack[ListNetworkConnectorsRequestTypeDef]
    ) -> ListNetworkConnectorsResponseTypeDef:
        """
        Returns a list of the network connectors.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/list_network_connectors.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#list_network_connectors)
        """

    def list_plan_violations(
        self, **kwargs: Unpack[ListPlanViolationsRequestTypeDef]
    ) -> ListPlanViolationsResponseTypeDef:
        """
        List the violations preventing an account to change flat rate plans.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/list_plan_violations.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#list_plan_violations)
        """

    def list_repositories(
        self, **kwargs: Unpack[ListRepositoriesRequestTypeDef]
    ) -> ListRepositoriesResponseTypeDef:
        """
        Lists the repositories that a Git connection can access.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/list_repositories.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#list_repositories)
        """

    def list_source_uploads(
        self, **kwargs: Unpack[ListSourceUploadsRequestTypeDef]
    ) -> ListSourceUploadsResponseTypeDef:
        """
        Returns a list of the source uploads in the account.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/list_source_uploads.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#list_source_uploads)
        """

    def list_tags_for_resource(
        self, **kwargs: Unpack[ListTagsForResourceRequestTypeDef]
    ) -> ListTagsForResourceResponseTypeDef:
        """
        Returns the tags for an Amplify resource.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/list_tags_for_resource.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#list_tags_for_resource)
        """

    def put_environment_variables(
        self, **kwargs: Unpack[PutEnvironmentVariablesRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Updates environment variables for an environment of a Gen 3 app.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/put_environment_variables.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#put_environment_variables)
        """

    def put_identity_provider_config(
        self, **kwargs: Unpack[PutIdentityProviderConfigRequestTypeDef]
    ) -> PutIdentityProviderConfigResponseTypeDef:
        """
        Updates the identity provider configuration for a Gen 3 app.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/put_identity_provider_config.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#put_identity_provider_config)
        """

    def reset_cache(self, **kwargs: Unpack[ResetCacheInputTypeDef]) -> dict[str, Any]:
        """
        Removes cached content for a deployment of an environment by cache tag.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/reset_cache.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#reset_cache)
        """

    def restore_branch(
        self, **kwargs: Unpack[RestoreBranchRequestTypeDef]
    ) -> RestoreBranchResponseTypeDef:
        """
        Restores the data of the production branch to a point in time in a new branch
        of the Production environment.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/restore_branch.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#restore_branch)
        """

    def resume_backend(
        self, **kwargs: Unpack[ResumeBackendRequestTypeDef]
    ) -> ResumeBackendResponseTypeDef:
        """
        Resumes the paused backend of an app by restoring its database from a snapshot.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/resume_backend.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#resume_backend)
        """

    def revoke_api_key(
        self, **kwargs: Unpack[RevokeApiKeyRequestTypeDef]
    ) -> RevokeApiKeyResponseTypeDef:
        """
        Revokes an API key for a branch.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/revoke_api_key.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#revoke_api_key)
        """

    def rotate_identity_provider_secret(
        self, **kwargs: Unpack[RotateIdentityProviderSecretRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Rotates the client secret for the identity provider configuration of a Gen 3
        app.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/rotate_identity_provider_secret.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#rotate_identity_provider_secret)
        """

    def start_authorization_flow(
        self, **kwargs: Unpack[StartAuthorizationFlowRequestTypeDef]
    ) -> StartAuthorizationFlowResponseTypeDef:
        """
        Starts connecting a GitHub or GitLab account to your AWS account.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/start_authorization_flow.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#start_authorization_flow)
        """

    def start_cache_revalidation(
        self, **kwargs: Unpack[StartCacheRevalidationInputTypeDef]
    ) -> dict[str, Any]:
        """
        Revalidates cached content for a deployment of an environment by cache tag.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/start_cache_revalidation.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#start_cache_revalidation)
        """

    def tag_resource(self, **kwargs: Unpack[TagResourceRequestTypeDef]) -> dict[str, Any]:
        """
        Adds tags to an Amplify resource.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/tag_resource.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#tag_resource)
        """

    def untag_resource(self, **kwargs: Unpack[UntagResourceRequestTypeDef]) -> dict[str, Any]:
        """
        Removes tags from an Amplify resource.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/untag_resource.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#untag_resource)
        """

    def update_access_control(
        self, **kwargs: Unpack[UpdateAccessControlRequestTypeDef]
    ) -> UpdateAccessControlResponseTypeDef:
        """
        Updates the access control configuration for an environment of a Gen 3 app.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/update_access_control.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#update_access_control)
        """

    def update_alias_routing(
        self, **kwargs: Unpack[UpdateAliasRoutingRequestTypeDef]
    ) -> UpdateAliasRoutingResponseTypeDef:
        """
        Updates the traffic routing for an alias of an environment.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/update_alias_routing.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#update_alias_routing)
        """

    def update_app(self, **kwargs: Unpack[UpdateAppRequestTypeDef]) -> dict[str, Any]:
        """
        Updates a Gen 3 app.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/update_app.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#update_app)
        """

    def update_domain_association(
        self, **kwargs: Unpack[UpdateDomainAssociationRequestTypeDef]
    ) -> UpdateDomainAssociationResponseTypeDef:
        """
        Updates a domain association for a Gen 3 app.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/update_domain_association.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#update_domain_association)
        """

    def update_environment(
        self, **kwargs: Unpack[UpdateEnvironmentRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Updates an environment for a Gen 3 app.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/update_environment.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#update_environment)
        """

    def update_integration_configuration(
        self, **kwargs: Unpack[UpdateIntegrationConfigurationRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Updates an integration configuration.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/update_integration_configuration.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#update_integration_configuration)
        """

    def update_network_connector(
        self, **kwargs: Unpack[UpdateNetworkConnectorRequestTypeDef]
    ) -> UpdateNetworkConnectorResponseTypeDef:
        """
        Updates a network connector.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/update_network_connector.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#update_network_connector)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["get_environments_for_network_connector"]
    ) -> GetEnvironmentsForNetworkConnectorPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_access_controls"]
    ) -> ListAccessControlsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_aliases"]
    ) -> ListAliasesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_api_keys"]
    ) -> ListApiKeysPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_apps"]
    ) -> ListAppsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_branches"]
    ) -> ListBranchesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_deployments_for_app"]
    ) -> ListDeploymentsForAppPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_deployments_for_environment"]
    ) -> ListDeploymentsForEnvironmentPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_domain_associations_for_account"]
    ) -> ListDomainAssociationsForAccountPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_domain_associations_for_app"]
    ) -> ListDomainAssociationsForAppPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_environment_variables"]
    ) -> ListEnvironmentVariablesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_environments"]
    ) -> ListEnvironmentsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_git_branches"]
    ) -> ListGitBranchesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_git_connections"]
    ) -> ListGitConnectionsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_integration_configurations"]
    ) -> ListIntegrationConfigurationsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_integration_connections"]
    ) -> ListIntegrationConnectionsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_integration_types"]
    ) -> ListIntegrationTypesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_network_connectors"]
    ) -> ListNetworkConnectorsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_plan_violations"]
    ) -> ListPlanViolationsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_repositories"]
    ) -> ListRepositoriesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_source_uploads"]
    ) -> ListSourceUploadsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/client/#get_paginator)
        """
