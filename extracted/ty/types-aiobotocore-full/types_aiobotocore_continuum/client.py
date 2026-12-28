"""
Type annotations for continuum service Client.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/client/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session
    from types_aiobotocore_continuum.client import ContinuumClient

    session = get_session()
    async with session.create_client("continuum") as client:
        client: ContinuumClient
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
    ListAssociatedCollectorsPaginator,
    ListAssociatedEnvironmentsPaginator,
    ListCodeFindingsPaginator,
    ListCodeIssueArtifactsPaginator,
    ListCodeIssuesPaginator,
    ListCodeScansPaginator,
    ListDecisionEvidencePaginator,
    ListEnvironmentsPaginator,
    ListIntegrationsPaginator,
    ListPackageDecisionsPaginator,
    ListSupplyChainPoliciesPaginator,
    ListSupplyChainPolicyExceptionsPaginator,
)
from .type_defs import (
    AssociateCollectorInputTypeDef,
    AssociateCollectorOutputTypeDef,
    CreateCodeFindingInputTypeDef,
    CreateCodeFindingOutputTypeDef,
    CreateCodeScanInputTypeDef,
    CreateCodeScanOutputTypeDef,
    CreateCollectorInputTypeDef,
    CreateCollectorOutputTypeDef,
    CreateEnvironmentInputTypeDef,
    CreateEnvironmentOutputTypeDef,
    CreateIntegrationInputTypeDef,
    CreateIntegrationOutputTypeDef,
    CreatePackageDecisionRequestTypeDef,
    CreatePackageDecisionResponseTypeDef,
    CreateSupplyChainPolicyExceptionRequestTypeDef,
    CreateSupplyChainPolicyExceptionResponseTypeDef,
    CreateSupplyChainPolicyRequestTypeDef,
    CreateSupplyChainPolicyResponseTypeDef,
    DeleteCollectorInputTypeDef,
    DeleteEnvironmentInputTypeDef,
    DeleteIntegrationInputTypeDef,
    DeleteSupplyChainPolicyExceptionRequestTypeDef,
    DeleteSupplyChainPolicyRequestTypeDef,
    DisassociateCollectorInputTypeDef,
    EmptyResponseMetadataTypeDef,
    GetCodeFindingInputTypeDef,
    GetCodeFindingOutputTypeDef,
    GetCodeIssueArtifactInputTypeDef,
    GetCodeIssueArtifactOutputTypeDef,
    GetCodeIssueInputTypeDef,
    GetCodeIssueOutputTypeDef,
    GetCodeScanInputTypeDef,
    GetCodeScanOutputTypeDef,
    GetCollectorDataAccessAuthorizationInputTypeDef,
    GetCollectorInputTypeDef,
    GetCollectorOutputTypeDef,
    GetEnvironmentInputTypeDef,
    GetEnvironmentOutputTypeDef,
    GetIntegrationInputTypeDef,
    GetIntegrationOutputTypeDef,
    GetPackageDecisionRequestTypeDef,
    GetPackageDecisionResponseTypeDef,
    GetResourcePolicyInputTypeDef,
    GetResourcePolicyOutputTypeDef,
    GetSupplyChainManagedPolicyRequestTypeDef,
    GetSupplyChainManagedPolicyResponseTypeDef,
    GetSupplyChainPolicyExceptionRequestTypeDef,
    GetSupplyChainPolicyExceptionResponseTypeDef,
    GetSupplyChainPolicyRequestTypeDef,
    GetSupplyChainPolicyResponseTypeDef,
    GetVulnerabilityRequestTypeDef,
    GetVulnerabilityResponseTypeDef,
    ListAssociatedCollectorsInputTypeDef,
    ListAssociatedCollectorsOutputTypeDef,
    ListAssociatedEnvironmentsInputTypeDef,
    ListAssociatedEnvironmentsOutputTypeDef,
    ListCodeFindingsInputTypeDef,
    ListCodeFindingsOutputTypeDef,
    ListCodeIssueArtifactsInputTypeDef,
    ListCodeIssueArtifactsOutputTypeDef,
    ListCodeIssuesInputTypeDef,
    ListCodeIssuesOutputTypeDef,
    ListCodeScansInputTypeDef,
    ListCodeScansOutputTypeDef,
    ListCollectorsOutputTypeDef,
    ListDecisionEvidenceRequestTypeDef,
    ListDecisionEvidenceResponseTypeDef,
    ListEnvironmentsInputTypeDef,
    ListEnvironmentsOutputTypeDef,
    ListIntegrationsInputTypeDef,
    ListIntegrationsOutputTypeDef,
    ListPackageDecisionsRequestTypeDef,
    ListPackageDecisionsResponseTypeDef,
    ListSupplyChainPoliciesRequestTypeDef,
    ListSupplyChainPoliciesResponseTypeDef,
    ListSupplyChainPolicyExceptionsRequestTypeDef,
    ListSupplyChainPolicyExceptionsResponseTypeDef,
    ListTagsForResourceInputTypeDef,
    ListTagsForResourceOutputTypeDef,
    PutResourcePolicyInputTypeDef,
    PutResourcePolicyOutputTypeDef,
    StartIntegrationAuthorizationInputTypeDef,
    StartIntegrationAuthorizationOutputTypeDef,
    TagResourceInputTypeDef,
    UntagResourceInputTypeDef,
    UpdateCollectorInputTypeDef,
    UpdateCollectorOutputTypeDef,
    UpdateEnvironmentInputTypeDef,
    UpdateEnvironmentOutputTypeDef,
    UpdateIntegrationInputTypeDef,
    UpdateIntegrationOutputTypeDef,
    UpdateSupplyChainPolicyExceptionRequestTypeDef,
    UpdateSupplyChainPolicyExceptionResponseTypeDef,
    UpdateSupplyChainPolicyRequestTypeDef,
    UpdateSupplyChainPolicyResponseTypeDef,
)
from .waiter import CodeScanSucceededWaiter

if sys.version_info >= (3, 12):
    from typing import Literal, Self, Unpack
else:
    from typing_extensions import Literal, Self, Unpack


__all__ = ("ContinuumClient",)


class Exceptions(BaseClientExceptions):
    AccessDeniedException: type[BotocoreClientError]
    ClientError: type[BotocoreClientError]
    ConflictException: type[BotocoreClientError]
    InternalServerException: type[BotocoreClientError]
    ResourceNotFoundException: type[BotocoreClientError]
    ServiceQuotaExceededException: type[BotocoreClientError]
    ThrottlingException: type[BotocoreClientError]
    ValidationException: type[BotocoreClientError]


class ContinuumClient(AioBaseClient):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum.html#Continuum.Client)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/client/)
    """

    meta: ClientMeta

    @property
    def exceptions(self) -> Exceptions:
        """
        ContinuumClient exceptions.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum.html#Continuum.Client)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/client/#exceptions)
        """

    def can_paginate(self, operation_name: str) -> bool:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/can_paginate.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/client/#can_paginate)
        """

    async def generate_presigned_url(
        self,
        ClientMethod: str,
        Params: Mapping[str, Any] = ...,
        ExpiresIn: int = 3600,
        HttpMethod: str = ...,
    ) -> str:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/generate_presigned_url.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/client/#generate_presigned_url)
        """

    async def associate_collector(
        self, **kwargs: Unpack[AssociateCollectorInputTypeDef]
    ) -> AssociateCollectorOutputTypeDef:
        """
        Associates one Collector with this Environment and configures the customer role
        Continuum uses to authorize access to associated Collector data.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/associate_collector.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/client/#associate_collector)
        """

    async def create_code_finding(
        self, **kwargs: Unpack[CreateCodeFindingInputTypeDef]
    ) -> CreateCodeFindingOutputTypeDef:
        """
        Ingests a customer-supplied security finding into an environment.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/create_code_finding.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/client/#create_code_finding)
        """

    async def create_code_scan(
        self, **kwargs: Unpack[CreateCodeScanInputTypeDef]
    ) -> CreateCodeScanOutputTypeDef:
        """
        Creates an explicit scan request for one environment.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/create_code_scan.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/client/#create_code_scan)
        """

    async def create_collector(
        self, **kwargs: Unpack[CreateCollectorInputTypeDef]
    ) -> CreateCollectorOutputTypeDef:
        """
        Creates the Collector for the caller's account.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/create_collector.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/client/#create_collector)
        """

    async def create_environment(
        self, **kwargs: Unpack[CreateEnvironmentInputTypeDef]
    ) -> CreateEnvironmentOutputTypeDef:
        """
        Creates an environment and starts its validation and any requested provisioning.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/create_environment.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/client/#create_environment)
        """

    async def create_integration(
        self, **kwargs: Unpack[CreateIntegrationInputTypeDef]
    ) -> CreateIntegrationOutputTypeDef:
        """
        Creates a Continuum Integration.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/create_integration.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/client/#create_integration)
        """

    async def create_package_decision(
        self, **kwargs: Unpack[CreatePackageDecisionRequestTypeDef]
    ) -> CreatePackageDecisionResponseTypeDef:
        """
        Evaluates one package against the service-managed malicious-package baseline
        and the calling account's policies, and records an immutable decision.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/create_package_decision.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/client/#create_package_decision)
        """

    async def create_supply_chain_policy(
        self, **kwargs: Unpack[CreateSupplyChainPolicyRequestTypeDef]
    ) -> CreateSupplyChainPolicyResponseTypeDef:
        """
        Creates a Supply Chain policy in the calling account and Region.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/create_supply_chain_policy.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/client/#create_supply_chain_policy)
        """

    async def create_supply_chain_policy_exception(
        self, **kwargs: Unpack[CreateSupplyChainPolicyExceptionRequestTypeDef]
    ) -> CreateSupplyChainPolicyExceptionResponseTypeDef:
        """
        Creates a policy exception that suppresses specific rules of one policy,
        customer-managed or service-managed, for packages that match a package
        identity, until the exception expires.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/create_supply_chain_policy_exception.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/client/#create_supply_chain_policy_exception)
        """

    async def delete_collector(
        self, **kwargs: Unpack[DeleteCollectorInputTypeDef]
    ) -> EmptyResponseMetadataTypeDef:
        """
        Deletes the Collector for the caller's account.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/delete_collector.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/client/#delete_collector)
        """

    async def delete_environment(
        self, **kwargs: Unpack[DeleteEnvironmentInputTypeDef]
    ) -> EmptyResponseMetadataTypeDef:
        """
        Deletes an environment and its associated resources.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/delete_environment.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/client/#delete_environment)
        """

    async def delete_integration(
        self, **kwargs: Unpack[DeleteIntegrationInputTypeDef]
    ) -> EmptyResponseMetadataTypeDef:
        """
        Deletes a Continuum integration owned by the forwarded customer account.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/delete_integration.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/client/#delete_integration)
        """

    async def delete_supply_chain_policy(
        self, **kwargs: Unpack[DeleteSupplyChainPolicyRequestTypeDef]
    ) -> EmptyResponseMetadataTypeDef:
        """
        Deletes a policy and every policy exception that references it.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/delete_supply_chain_policy.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/client/#delete_supply_chain_policy)
        """

    async def delete_supply_chain_policy_exception(
        self, **kwargs: Unpack[DeleteSupplyChainPolicyExceptionRequestTypeDef]
    ) -> EmptyResponseMetadataTypeDef:
        """
        Deletes a policy exception.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/delete_supply_chain_policy_exception.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/client/#delete_supply_chain_policy_exception)
        """

    async def disassociate_collector(
        self, **kwargs: Unpack[DisassociateCollectorInputTypeDef]
    ) -> EmptyResponseMetadataTypeDef:
        """
        Removes one Collector association from this Environment, preserving its other
        associations.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/disassociate_collector.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/client/#disassociate_collector)
        """

    async def get_code_finding(
        self, **kwargs: Unpack[GetCodeFindingInputTypeDef]
    ) -> GetCodeFindingOutputTypeDef:
        """
        Retrieves the current state and details of a finding.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/get_code_finding.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/client/#get_code_finding)
        """

    async def get_code_issue(
        self, **kwargs: Unpack[GetCodeIssueInputTypeDef]
    ) -> GetCodeIssueOutputTypeDef:
        """
        Retrieves the current state and details of an issue.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/get_code_issue.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/client/#get_code_issue)
        """

    async def get_code_issue_artifact(
        self, **kwargs: Unpack[GetCodeIssueArtifactInputTypeDef]
    ) -> GetCodeIssueArtifactOutputTypeDef:
        """
        Retrieves one immutable artifact attached to an issue, including its content.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/get_code_issue_artifact.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/client/#get_code_issue_artifact)
        """

    async def get_code_scan(
        self, **kwargs: Unpack[GetCodeScanInputTypeDef]
    ) -> GetCodeScanOutputTypeDef:
        """
        Retrieves one customer-visible environment scan.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/get_code_scan.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/client/#get_code_scan)
        """

    async def get_collector(
        self, **kwargs: Unpack[GetCollectorInputTypeDef]
    ) -> GetCollectorOutputTypeDef:
        """
        Retrieves the current state of the Collector for the caller's account.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/get_collector.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/client/#get_collector)
        """

    async def get_collector_data_access_authorization(
        self, **kwargs: Unpack[GetCollectorDataAccessAuthorizationInputTypeDef]
    ) -> dict[str, Any]:
        """
        Authorizes an Environment's access to a Collector's data.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/get_collector_data_access_authorization.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/client/#get_collector_data_access_authorization)
        """

    async def get_environment(
        self, **kwargs: Unpack[GetEnvironmentInputTypeDef]
    ) -> GetEnvironmentOutputTypeDef:
        """
        Retrieves the current state and configuration of an environment.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/get_environment.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/client/#get_environment)
        """

    async def get_integration(
        self, **kwargs: Unpack[GetIntegrationInputTypeDef]
    ) -> GetIntegrationOutputTypeDef:
        """
        Reads a Continuum integration owned by the forwarded customer account.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/get_integration.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/client/#get_integration)
        """

    async def get_package_decision(
        self, **kwargs: Unpack[GetPackageDecisionRequestTypeDef]
    ) -> GetPackageDecisionResponseTypeDef:
        """
        Returns one package decision owned by the calling account.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/get_package_decision.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/client/#get_package_decision)
        """

    async def get_resource_policy(
        self, **kwargs: Unpack[GetResourcePolicyInputTypeDef]
    ) -> GetResourcePolicyOutputTypeDef:
        """
        Retrieves the resource policy attached to a Continuum resource.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/get_resource_policy.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/client/#get_resource_policy)
        """

    async def get_supply_chain_managed_policy(
        self, **kwargs: Unpack[GetSupplyChainManagedPolicyRequestTypeDef]
    ) -> GetSupplyChainManagedPolicyResponseTypeDef:
        """
        Returns one read-only policy created and managed by an AWS service, such as the
        malicious-package baseline.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/get_supply_chain_managed_policy.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/client/#get_supply_chain_managed_policy)
        """

    async def get_supply_chain_policy(
        self, **kwargs: Unpack[GetSupplyChainPolicyRequestTypeDef]
    ) -> GetSupplyChainPolicyResponseTypeDef:
        """
        Returns one policy owned by the calling account.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/get_supply_chain_policy.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/client/#get_supply_chain_policy)
        """

    async def get_supply_chain_policy_exception(
        self, **kwargs: Unpack[GetSupplyChainPolicyExceptionRequestTypeDef]
    ) -> GetSupplyChainPolicyExceptionResponseTypeDef:
        """
        Returns one policy exception owned by the calling account, with its status
        computed from expiresAt.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/get_supply_chain_policy_exception.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/client/#get_supply_chain_policy_exception)
        """

    async def get_vulnerability(
        self, **kwargs: Unpack[GetVulnerabilityRequestTypeDef]
    ) -> GetVulnerabilityResponseTypeDef:
        """
        Returns metadata for one vulnerability ID, such as an ID from
        MandatoryBaselineEvidence.vulnerabilityIds.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/get_vulnerability.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/client/#get_vulnerability)
        """

    async def list_associated_collectors(
        self, **kwargs: Unpack[ListAssociatedCollectorsInputTypeDef]
    ) -> ListAssociatedCollectorsOutputTypeDef:
        """
        Lists the Collectors currently associated with one Environment in ascending
        collectorId order.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/list_associated_collectors.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/client/#list_associated_collectors)
        """

    async def list_associated_environments(
        self, **kwargs: Unpack[ListAssociatedEnvironmentsInputTypeDef]
    ) -> ListAssociatedEnvironmentsOutputTypeDef:
        """
        Lists the Environments currently associated with one Collector in
        lexicographically ascending environmentArn order.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/list_associated_environments.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/client/#list_associated_environments)
        """

    async def list_code_findings(
        self, **kwargs: Unpack[ListCodeFindingsInputTypeDef]
    ) -> ListCodeFindingsOutputTypeDef:
        """
        Lists the findings in an environment in descending findingId order.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/list_code_findings.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/client/#list_code_findings)
        """

    async def list_code_issue_artifacts(
        self, **kwargs: Unpack[ListCodeIssueArtifactsInputTypeDef]
    ) -> ListCodeIssueArtifactsOutputTypeDef:
        """
        Lists the artifacts attached to an issue in descending artifactId order.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/list_code_issue_artifacts.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/client/#list_code_issue_artifacts)
        """

    async def list_code_issues(
        self, **kwargs: Unpack[ListCodeIssuesInputTypeDef]
    ) -> ListCodeIssuesOutputTypeDef:
        """
        Lists the issues in an environment in descending issueId order.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/list_code_issues.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/client/#list_code_issues)
        """

    async def list_code_scans(
        self, **kwargs: Unpack[ListCodeScansInputTypeDef]
    ) -> ListCodeScansOutputTypeDef:
        """
        Lists customer-visible scans for one environment in descending scanRunId order.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/list_code_scans.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/client/#list_code_scans)
        """

    async def list_collectors(self) -> ListCollectorsOutputTypeDef:
        """
        Lists the Collectors owned by the authenticated caller's account, including a
        Collector whose deletion is in progress.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/list_collectors.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/client/#list_collectors)
        """

    async def list_decision_evidence(
        self, **kwargs: Unpack[ListDecisionEvidenceRequestTypeDef]
    ) -> ListDecisionEvidenceResponseTypeDef:
        """
        Returns the immutable evidence recorded for one decision: which baseline,
        rules, and policy exceptions applied to the package.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/list_decision_evidence.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/client/#list_decision_evidence)
        """

    async def list_environments(
        self, **kwargs: Unpack[ListEnvironmentsInputTypeDef]
    ) -> ListEnvironmentsOutputTypeDef:
        """
        Lists all environments in your account in descending environmentId order.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/list_environments.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/client/#list_environments)
        """

    async def list_integrations(
        self, **kwargs: Unpack[ListIntegrationsInputTypeDef]
    ) -> ListIntegrationsOutputTypeDef:
        """
        Lists Continuum integrations owned by the forwarded customer account.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/list_integrations.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/client/#list_integrations)
        """

    async def list_package_decisions(
        self, **kwargs: Unpack[ListPackageDecisionsRequestTypeDef]
    ) -> ListPackageDecisionsResponseTypeDef:
        """
        Lists the package decisions made for the calling account, newest first by
        completedAt.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/list_package_decisions.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/client/#list_package_decisions)
        """

    async def list_supply_chain_policies(
        self, **kwargs: Unpack[ListSupplyChainPoliciesRequestTypeDef]
    ) -> ListSupplyChainPoliciesResponseTypeDef:
        """
        Lists customer-managed and service-managed policies visible to the calling
        account in the current Region.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/list_supply_chain_policies.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/client/#list_supply_chain_policies)
        """

    async def list_supply_chain_policy_exceptions(
        self, **kwargs: Unpack[ListSupplyChainPolicyExceptionsRequestTypeDef]
    ) -> ListSupplyChainPolicyExceptionsResponseTypeDef:
        """
        Lists policy exceptions owned by the calling account in the current Region.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/list_supply_chain_policy_exceptions.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/client/#list_supply_chain_policy_exceptions)
        """

    async def list_tags_for_resource(
        self, **kwargs: Unpack[ListTagsForResourceInputTypeDef]
    ) -> ListTagsForResourceOutputTypeDef:
        """
        Returns the tags on a Continuum resource.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/list_tags_for_resource.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/client/#list_tags_for_resource)
        """

    async def put_resource_policy(
        self, **kwargs: Unpack[PutResourcePolicyInputTypeDef]
    ) -> PutResourcePolicyOutputTypeDef:
        """
        Creates or replaces the resource policy attached to a Continuum resource.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/put_resource_policy.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/client/#put_resource_policy)
        """

    async def start_integration_authorization(
        self, **kwargs: Unpack[StartIntegrationAuthorizationInputTypeDef]
    ) -> StartIntegrationAuthorizationOutputTypeDef:
        """
        Starts an OAuth authorization for a new Continuum integration.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/start_integration_authorization.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/client/#start_integration_authorization)
        """

    async def tag_resource(self, **kwargs: Unpack[TagResourceInputTypeDef]) -> dict[str, Any]:
        """
        Adds tags to a Continuum resource, or changes the values of tags that it
        already has.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/tag_resource.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/client/#tag_resource)
        """

    async def untag_resource(self, **kwargs: Unpack[UntagResourceInputTypeDef]) -> dict[str, Any]:
        """
        Removes tags from a Continuum resource.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/untag_resource.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/client/#untag_resource)
        """

    async def update_collector(
        self, **kwargs: Unpack[UpdateCollectorInputTypeDef]
    ) -> UpdateCollectorOutputTypeDef:
        """
        Updates the customer-controlled mutable properties of a Collector.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/update_collector.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/client/#update_collector)
        """

    async def update_environment(
        self, **kwargs: Unpack[UpdateEnvironmentInputTypeDef]
    ) -> UpdateEnvironmentOutputTypeDef:
        """
        Updates the customer-controlled mutable properties of an environment.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/update_environment.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/client/#update_environment)
        """

    async def update_integration(
        self, **kwargs: Unpack[UpdateIntegrationInputTypeDef]
    ) -> UpdateIntegrationOutputTypeDef:
        """
        Updates a Continuum integration.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/update_integration.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/client/#update_integration)
        """

    async def update_supply_chain_policy(
        self, **kwargs: Unpack[UpdateSupplyChainPolicyRequestTypeDef]
    ) -> UpdateSupplyChainPolicyResponseTypeDef:
        """
        Updates an existing policy.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/update_supply_chain_policy.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/client/#update_supply_chain_policy)
        """

    async def update_supply_chain_policy_exception(
        self, **kwargs: Unpack[UpdateSupplyChainPolicyExceptionRequestTypeDef]
    ) -> UpdateSupplyChainPolicyExceptionResponseTypeDef:
        """
        Replaces the mutable fields of an active policy exception: the rules it
        suppresses, the package it applies to, the justification, and the expiry time.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/update_supply_chain_policy_exception.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/client/#update_supply_chain_policy_exception)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_associated_collectors"]
    ) -> ListAssociatedCollectorsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_associated_environments"]
    ) -> ListAssociatedEnvironmentsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_code_findings"]
    ) -> ListCodeFindingsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_code_issue_artifacts"]
    ) -> ListCodeIssueArtifactsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_code_issues"]
    ) -> ListCodeIssuesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_code_scans"]
    ) -> ListCodeScansPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_decision_evidence"]
    ) -> ListDecisionEvidencePaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_environments"]
    ) -> ListEnvironmentsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_integrations"]
    ) -> ListIntegrationsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_package_decisions"]
    ) -> ListPackageDecisionsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_supply_chain_policies"]
    ) -> ListSupplyChainPoliciesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_supply_chain_policy_exceptions"]
    ) -> ListSupplyChainPolicyExceptionsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/client/#get_paginator)
        """

    def get_waiter(  # type: ignore[override]
        self, waiter_name: Literal["code_scan_succeeded"]
    ) -> CodeScanSucceededWaiter:
        """
        Returns an object that can wait for some condition.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/get_waiter.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/client/#get_waiter)
        """

    async def __aenter__(self) -> Self:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum.html#Continuum.Client)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/client/)
        """

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum.html#Continuum.Client)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/client/)
        """
