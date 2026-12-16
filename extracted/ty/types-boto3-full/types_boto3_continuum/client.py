"""
Type annotations for continuum service Client.

[Documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from boto3.session import Session
    from types_boto3_continuum.client import ContinuumClient

    session = Session()
    client: ContinuumClient = session.client("continuum")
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
    ListPentestActorMessagesPaginator,
    ListPentestDiscoveredEndpointsPaginator,
    ListPentestFindingsPaginator,
    ListPentestIntegratedResourcesPaginator,
    ListPentestJobsPaginator,
    ListPentestJobTasksPaginator,
    ListPentestsPaginator,
    ListPentestThreatModelRunsPaginator,
    ListPentestThreatsPaginator,
    ListSupplyChainPoliciesPaginator,
    ListSupplyChainPolicyExceptionsPaginator,
    ListTargetDomainsPaginator,
)
from .type_defs import (
    AssociateCollectorInputTypeDef,
    AssociateCollectorOutputTypeDef,
    BatchDeletePentestsInputTypeDef,
    BatchDeletePentestsOutputTypeDef,
    BatchGetPentestFindingsInputTypeDef,
    BatchGetPentestFindingsOutputTypeDef,
    BatchGetPentestJobsInputTypeDef,
    BatchGetPentestJobsOutputTypeDef,
    BatchGetPentestJobTasksInputTypeDef,
    BatchGetPentestJobTasksOutputTypeDef,
    BatchGetPentestsInputTypeDef,
    BatchGetPentestsOutputTypeDef,
    BatchGetPentestThreatModelRunsInputTypeDef,
    BatchGetPentestThreatModelRunsOutputTypeDef,
    BatchGetPentestThreatsInputTypeDef,
    BatchGetPentestThreatsOutputTypeDef,
    BatchGetTargetDomainsInputTypeDef,
    BatchGetTargetDomainsOutputTypeDef,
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
    CreatePentestInputTypeDef,
    CreatePentestOutputTypeDef,
    CreateSupplyChainPolicyExceptionRequestTypeDef,
    CreateSupplyChainPolicyExceptionResponseTypeDef,
    CreateSupplyChainPolicyRequestTypeDef,
    CreateSupplyChainPolicyResponseTypeDef,
    CreateTargetDomainInputTypeDef,
    CreateTargetDomainOutputTypeDef,
    DeleteCollectorInputTypeDef,
    DeleteEnvironmentInputTypeDef,
    DeleteIntegrationInputTypeDef,
    DeleteSupplyChainPolicyExceptionRequestTypeDef,
    DeleteSupplyChainPolicyRequestTypeDef,
    DeleteTargetDomainInputTypeDef,
    DeleteTargetDomainOutputTypeDef,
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
    ListPentestActorMessagesInputTypeDef,
    ListPentestActorMessagesOutputTypeDef,
    ListPentestDiscoveredEndpointsInputTypeDef,
    ListPentestDiscoveredEndpointsOutputTypeDef,
    ListPentestFindingsInputTypeDef,
    ListPentestFindingsOutputTypeDef,
    ListPentestIntegratedResourcesInputTypeDef,
    ListPentestIntegratedResourcesOutputTypeDef,
    ListPentestJobsInputTypeDef,
    ListPentestJobsOutputTypeDef,
    ListPentestJobTasksInputTypeDef,
    ListPentestJobTasksOutputTypeDef,
    ListPentestsInputTypeDef,
    ListPentestsOutputTypeDef,
    ListPentestThreatModelRunsInputTypeDef,
    ListPentestThreatModelRunsOutputTypeDef,
    ListPentestThreatsInputTypeDef,
    ListPentestThreatsOutputTypeDef,
    ListSupplyChainPoliciesRequestTypeDef,
    ListSupplyChainPoliciesResponseTypeDef,
    ListSupplyChainPolicyExceptionsRequestTypeDef,
    ListSupplyChainPolicyExceptionsResponseTypeDef,
    ListTagsForResourceInputTypeDef,
    ListTagsForResourceOutputTypeDef,
    ListTargetDomainsInputTypeDef,
    ListTargetDomainsOutputTypeDef,
    PutResourcePolicyInputTypeDef,
    PutResourcePolicyOutputTypeDef,
    StartIntegrationAuthorizationInputTypeDef,
    StartIntegrationAuthorizationOutputTypeDef,
    StartPentestCodeRemediationInputTypeDef,
    StartPentestJobInputTypeDef,
    StartPentestJobOutputTypeDef,
    StartPentestThreatModelRunInputTypeDef,
    StartPentestThreatModelRunOutputTypeDef,
    StopPentestJobInputTypeDef,
    StopPentestThreatModelRunInputTypeDef,
    TagResourceInputTypeDef,
    UntagResourceInputTypeDef,
    UpdateCollectorInputTypeDef,
    UpdateCollectorOutputTypeDef,
    UpdateEnvironmentInputTypeDef,
    UpdateEnvironmentOutputTypeDef,
    UpdateIntegrationInputTypeDef,
    UpdateIntegrationOutputTypeDef,
    UpdatePentestFindingInputTypeDef,
    UpdatePentestInputTypeDef,
    UpdatePentestIntegratedResourcesInputTypeDef,
    UpdatePentestOutputTypeDef,
    UpdateSupplyChainPolicyExceptionRequestTypeDef,
    UpdateSupplyChainPolicyExceptionResponseTypeDef,
    UpdateSupplyChainPolicyRequestTypeDef,
    UpdateSupplyChainPolicyResponseTypeDef,
    UpdateTargetDomainInputTypeDef,
    UpdateTargetDomainOutputTypeDef,
    VerifyTargetDomainInputTypeDef,
    VerifyTargetDomainOutputTypeDef,
)
from .waiter import CodeScanSucceededWaiter

if sys.version_info >= (3, 12):
    from typing import Literal, Unpack
else:
    from typing_extensions import Literal, Unpack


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


class ContinuumClient(BaseClient):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum.html#Continuum.Client)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/)
    """

    meta: ClientMeta

    @property
    def exceptions(self) -> Exceptions:
        """
        ContinuumClient exceptions.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum.html#Continuum.Client)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#exceptions)
        """

    def can_paginate(self, operation_name: str) -> bool:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/can_paginate.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#can_paginate)
        """

    def generate_presigned_url(
        self,
        ClientMethod: str,
        Params: Mapping[str, Any] = ...,
        ExpiresIn: int = 3600,
        HttpMethod: str = ...,
    ) -> str:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/generate_presigned_url.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#generate_presigned_url)
        """

    def associate_collector(
        self, **kwargs: Unpack[AssociateCollectorInputTypeDef]
    ) -> AssociateCollectorOutputTypeDef:
        """
        Associates one Collector with this Environment and configures the customer role
        Continuum uses to authorize access to associated Collector data.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/associate_collector.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#associate_collector)
        """

    def batch_delete_pentests(
        self, **kwargs: Unpack[BatchDeletePentestsInputTypeDef]
    ) -> BatchDeletePentestsOutputTypeDef:
        """
        Deletes multiple penetration tests in a single request.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/batch_delete_pentests.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#batch_delete_pentests)
        """

    def batch_get_pentest_findings(
        self, **kwargs: Unpack[BatchGetPentestFindingsInputTypeDef]
    ) -> BatchGetPentestFindingsOutputTypeDef:
        """
        Retrieves multiple security testing findings in a single request.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/batch_get_pentest_findings.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#batch_get_pentest_findings)
        """

    def batch_get_pentest_job_tasks(
        self, **kwargs: Unpack[BatchGetPentestJobTasksInputTypeDef]
    ) -> BatchGetPentestJobTasksOutputTypeDef:
        """
        Retrieves multiple security testing tasks for a pentest job in a single request.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/batch_get_pentest_job_tasks.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#batch_get_pentest_job_tasks)
        """

    def batch_get_pentest_jobs(
        self, **kwargs: Unpack[BatchGetPentestJobsInputTypeDef]
    ) -> BatchGetPentestJobsOutputTypeDef:
        """
        Retrieves multiple security testing jobs in a single request.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/batch_get_pentest_jobs.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#batch_get_pentest_jobs)
        """

    def batch_get_pentest_threat_model_runs(
        self, **kwargs: Unpack[BatchGetPentestThreatModelRunsInputTypeDef]
    ) -> BatchGetPentestThreatModelRunsOutputTypeDef:
        """
        Retrieves details for one or more pentest threat model runs.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/batch_get_pentest_threat_model_runs.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#batch_get_pentest_threat_model_runs)
        """

    def batch_get_pentest_threats(
        self, **kwargs: Unpack[BatchGetPentestThreatsInputTypeDef]
    ) -> BatchGetPentestThreatsOutputTypeDef:
        """
        Retrieves details for one or more threats.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/batch_get_pentest_threats.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#batch_get_pentest_threats)
        """

    def batch_get_pentests(
        self, **kwargs: Unpack[BatchGetPentestsInputTypeDef]
    ) -> BatchGetPentestsOutputTypeDef:
        """
        Retrieves multiple penetration tests in a single request.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/batch_get_pentests.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#batch_get_pentests)
        """

    def batch_get_target_domains(
        self, **kwargs: Unpack[BatchGetTargetDomainsInputTypeDef]
    ) -> BatchGetTargetDomainsOutputTypeDef:
        """
        Retrieves multiple target domains in a single request.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/batch_get_target_domains.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#batch_get_target_domains)
        """

    def create_code_finding(
        self, **kwargs: Unpack[CreateCodeFindingInputTypeDef]
    ) -> CreateCodeFindingOutputTypeDef:
        """
        Ingests a customer-supplied security finding into an environment.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/create_code_finding.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#create_code_finding)
        """

    def create_code_scan(
        self, **kwargs: Unpack[CreateCodeScanInputTypeDef]
    ) -> CreateCodeScanOutputTypeDef:
        """
        Creates an explicit scan request for one environment.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/create_code_scan.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#create_code_scan)
        """

    def create_collector(
        self, **kwargs: Unpack[CreateCollectorInputTypeDef]
    ) -> CreateCollectorOutputTypeDef:
        """
        Creates the Collector for the caller's account.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/create_collector.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#create_collector)
        """

    def create_environment(
        self, **kwargs: Unpack[CreateEnvironmentInputTypeDef]
    ) -> CreateEnvironmentOutputTypeDef:
        """
        Creates an environment and starts its validation and any requested provisioning.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/create_environment.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#create_environment)
        """

    def create_integration(
        self, **kwargs: Unpack[CreateIntegrationInputTypeDef]
    ) -> CreateIntegrationOutputTypeDef:
        """
        Creates a new integration with an external source provider.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/create_integration.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#create_integration)
        """

    def create_package_decision(
        self, **kwargs: Unpack[CreatePackageDecisionRequestTypeDef]
    ) -> CreatePackageDecisionResponseTypeDef:
        """
        Evaluates one package against the service-managed malicious-package baseline
        and the calling account's policies, and records an immutable decision.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/create_package_decision.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#create_package_decision)
        """

    def create_pentest(
        self, **kwargs: Unpack[CreatePentestInputTypeDef]
    ) -> CreatePentestOutputTypeDef:
        """
        Creates a new penetration test configuration.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/create_pentest.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#create_pentest)
        """

    def create_supply_chain_policy(
        self, **kwargs: Unpack[CreateSupplyChainPolicyRequestTypeDef]
    ) -> CreateSupplyChainPolicyResponseTypeDef:
        """
        Creates a Supply Chain policy in the calling account and Region.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/create_supply_chain_policy.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#create_supply_chain_policy)
        """

    def create_supply_chain_policy_exception(
        self, **kwargs: Unpack[CreateSupplyChainPolicyExceptionRequestTypeDef]
    ) -> CreateSupplyChainPolicyExceptionResponseTypeDef:
        """
        Creates a policy exception that suppresses specific rules of one policy,
        customer-managed or service-managed, for packages that match a package
        identity, until the exception expires.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/create_supply_chain_policy_exception.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#create_supply_chain_policy_exception)
        """

    def create_target_domain(
        self, **kwargs: Unpack[CreateTargetDomainInputTypeDef]
    ) -> CreateTargetDomainOutputTypeDef:
        """
        Creates a target domain.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/create_target_domain.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#create_target_domain)
        """

    def delete_collector(
        self, **kwargs: Unpack[DeleteCollectorInputTypeDef]
    ) -> EmptyResponseMetadataTypeDef:
        """
        Deletes the Collector for the caller's account.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/delete_collector.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#delete_collector)
        """

    def delete_environment(
        self, **kwargs: Unpack[DeleteEnvironmentInputTypeDef]
    ) -> EmptyResponseMetadataTypeDef:
        """
        Deletes an environment and its associated resources.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/delete_environment.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#delete_environment)
        """

    def delete_integration(
        self, **kwargs: Unpack[DeleteIntegrationInputTypeDef]
    ) -> EmptyResponseMetadataTypeDef:
        """
        Deletes an integration and releases its name and account quota.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/delete_integration.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#delete_integration)
        """

    def delete_supply_chain_policy(
        self, **kwargs: Unpack[DeleteSupplyChainPolicyRequestTypeDef]
    ) -> EmptyResponseMetadataTypeDef:
        """
        Deletes a policy and every policy exception that references it.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/delete_supply_chain_policy.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#delete_supply_chain_policy)
        """

    def delete_supply_chain_policy_exception(
        self, **kwargs: Unpack[DeleteSupplyChainPolicyExceptionRequestTypeDef]
    ) -> EmptyResponseMetadataTypeDef:
        """
        Deletes a policy exception.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/delete_supply_chain_policy_exception.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#delete_supply_chain_policy_exception)
        """

    def delete_target_domain(
        self, **kwargs: Unpack[DeleteTargetDomainInputTypeDef]
    ) -> DeleteTargetDomainOutputTypeDef:
        """
        Deletes a target domain record.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/delete_target_domain.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#delete_target_domain)
        """

    def disassociate_collector(
        self, **kwargs: Unpack[DisassociateCollectorInputTypeDef]
    ) -> EmptyResponseMetadataTypeDef:
        """
        Removes one Collector association from this Environment, preserving its other
        associations.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/disassociate_collector.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#disassociate_collector)
        """

    def get_code_finding(
        self, **kwargs: Unpack[GetCodeFindingInputTypeDef]
    ) -> GetCodeFindingOutputTypeDef:
        """
        Retrieves the current state and details of a finding.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/get_code_finding.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#get_code_finding)
        """

    def get_code_issue(
        self, **kwargs: Unpack[GetCodeIssueInputTypeDef]
    ) -> GetCodeIssueOutputTypeDef:
        """
        Retrieves the current state and details of an issue.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/get_code_issue.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#get_code_issue)
        """

    def get_code_issue_artifact(
        self, **kwargs: Unpack[GetCodeIssueArtifactInputTypeDef]
    ) -> GetCodeIssueArtifactOutputTypeDef:
        """
        Retrieves one immutable artifact attached to an issue, including its content.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/get_code_issue_artifact.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#get_code_issue_artifact)
        """

    def get_code_scan(self, **kwargs: Unpack[GetCodeScanInputTypeDef]) -> GetCodeScanOutputTypeDef:
        """
        Retrieves one customer-visible environment scan.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/get_code_scan.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#get_code_scan)
        """

    def get_collector(
        self, **kwargs: Unpack[GetCollectorInputTypeDef]
    ) -> GetCollectorOutputTypeDef:
        """
        Retrieves the current state of the Collector for the caller's account.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/get_collector.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#get_collector)
        """

    def get_collector_data_access_authorization(
        self, **kwargs: Unpack[GetCollectorDataAccessAuthorizationInputTypeDef]
    ) -> dict[str, Any]:
        """
        Authorizes an Environment's access to a Collector's data.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/get_collector_data_access_authorization.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#get_collector_data_access_authorization)
        """

    def get_environment(
        self, **kwargs: Unpack[GetEnvironmentInputTypeDef]
    ) -> GetEnvironmentOutputTypeDef:
        """
        Retrieves the current state and configuration of an environment.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/get_environment.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#get_environment)
        """

    def get_integration(
        self, **kwargs: Unpack[GetIntegrationInputTypeDef]
    ) -> GetIntegrationOutputTypeDef:
        """
        Retrieves information about an integration.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/get_integration.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#get_integration)
        """

    def get_package_decision(
        self, **kwargs: Unpack[GetPackageDecisionRequestTypeDef]
    ) -> GetPackageDecisionResponseTypeDef:
        """
        Returns one package decision owned by the calling account.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/get_package_decision.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#get_package_decision)
        """

    def get_resource_policy(
        self, **kwargs: Unpack[GetResourcePolicyInputTypeDef]
    ) -> GetResourcePolicyOutputTypeDef:
        """
        Retrieves the resource policy attached to a Continuum resource.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/get_resource_policy.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#get_resource_policy)
        """

    def get_supply_chain_managed_policy(
        self, **kwargs: Unpack[GetSupplyChainManagedPolicyRequestTypeDef]
    ) -> GetSupplyChainManagedPolicyResponseTypeDef:
        """
        Returns one read-only policy created and managed by an AWS service, such as the
        malicious-package baseline.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/get_supply_chain_managed_policy.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#get_supply_chain_managed_policy)
        """

    def get_supply_chain_policy(
        self, **kwargs: Unpack[GetSupplyChainPolicyRequestTypeDef]
    ) -> GetSupplyChainPolicyResponseTypeDef:
        """
        Returns one policy owned by the calling account.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/get_supply_chain_policy.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#get_supply_chain_policy)
        """

    def get_supply_chain_policy_exception(
        self, **kwargs: Unpack[GetSupplyChainPolicyExceptionRequestTypeDef]
    ) -> GetSupplyChainPolicyExceptionResponseTypeDef:
        """
        Returns one policy exception owned by the calling account, with its status
        computed from expiresAt.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/get_supply_chain_policy_exception.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#get_supply_chain_policy_exception)
        """

    def get_vulnerability(
        self, **kwargs: Unpack[GetVulnerabilityRequestTypeDef]
    ) -> GetVulnerabilityResponseTypeDef:
        """
        Returns metadata for one vulnerability ID, such as an ID from
        MandatoryBaselineEvidence.vulnerabilityIds.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/get_vulnerability.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#get_vulnerability)
        """

    def list_associated_collectors(
        self, **kwargs: Unpack[ListAssociatedCollectorsInputTypeDef]
    ) -> ListAssociatedCollectorsOutputTypeDef:
        """
        Lists the Collectors currently associated with one Environment in ascending
        collectorId order.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/list_associated_collectors.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#list_associated_collectors)
        """

    def list_associated_environments(
        self, **kwargs: Unpack[ListAssociatedEnvironmentsInputTypeDef]
    ) -> ListAssociatedEnvironmentsOutputTypeDef:
        """
        Lists the Environments currently associated with one Collector in
        lexicographically ascending environmentArn order.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/list_associated_environments.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#list_associated_environments)
        """

    def list_code_findings(
        self, **kwargs: Unpack[ListCodeFindingsInputTypeDef]
    ) -> ListCodeFindingsOutputTypeDef:
        """
        Lists the findings in an environment in descending findingId order.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/list_code_findings.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#list_code_findings)
        """

    def list_code_issue_artifacts(
        self, **kwargs: Unpack[ListCodeIssueArtifactsInputTypeDef]
    ) -> ListCodeIssueArtifactsOutputTypeDef:
        """
        Lists the artifacts attached to an issue in descending artifactId order.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/list_code_issue_artifacts.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#list_code_issue_artifacts)
        """

    def list_code_issues(
        self, **kwargs: Unpack[ListCodeIssuesInputTypeDef]
    ) -> ListCodeIssuesOutputTypeDef:
        """
        Lists the issues in an environment in descending issueId order.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/list_code_issues.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#list_code_issues)
        """

    def list_code_scans(
        self, **kwargs: Unpack[ListCodeScansInputTypeDef]
    ) -> ListCodeScansOutputTypeDef:
        """
        Lists customer-visible scans for one environment in descending scanRunId order.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/list_code_scans.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#list_code_scans)
        """

    def list_collectors(self) -> ListCollectorsOutputTypeDef:
        """
        Lists the Collectors owned by the authenticated caller's account, including a
        Collector whose deletion is in progress.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/list_collectors.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#list_collectors)
        """

    def list_decision_evidence(
        self, **kwargs: Unpack[ListDecisionEvidenceRequestTypeDef]
    ) -> ListDecisionEvidenceResponseTypeDef:
        """
        Returns the immutable evidence recorded for one decision: which baseline,
        rules, and policy exceptions applied to the package.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/list_decision_evidence.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#list_decision_evidence)
        """

    def list_environments(
        self, **kwargs: Unpack[ListEnvironmentsInputTypeDef]
    ) -> ListEnvironmentsOutputTypeDef:
        """
        Lists all environments in your account in descending environmentId order.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/list_environments.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#list_environments)
        """

    def list_integrations(
        self, **kwargs: Unpack[ListIntegrationsInputTypeDef]
    ) -> ListIntegrationsOutputTypeDef:
        """
        Lists the integrations in your account in descending integrationId order.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/list_integrations.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#list_integrations)
        """

    def list_package_decisions(
        self, **kwargs: Unpack[ListPackageDecisionsRequestTypeDef]
    ) -> ListPackageDecisionsResponseTypeDef:
        """
        Lists the package decisions made for the calling account, newest first by
        completedAt.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/list_package_decisions.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#list_package_decisions)
        """

    def list_pentest_actor_messages(
        self, **kwargs: Unpack[ListPentestActorMessagesInputTypeDef]
    ) -> ListPentestActorMessagesOutputTypeDef:
        """
        Lists the MFA messages received for an actor at its server-generated address.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/list_pentest_actor_messages.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#list_pentest_actor_messages)
        """

    def list_pentest_discovered_endpoints(
        self, **kwargs: Unpack[ListPentestDiscoveredEndpointsInputTypeDef]
    ) -> ListPentestDiscoveredEndpointsOutputTypeDef:
        """
        Lists discovered endpoints associated with a pentest job with optional URI
        prefix filtering.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/list_pentest_discovered_endpoints.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#list_pentest_discovered_endpoints)
        """

    def list_pentest_findings(
        self, **kwargs: Unpack[ListPentestFindingsInputTypeDef]
    ) -> ListPentestFindingsOutputTypeDef:
        """
        Lists findings with filtering and pagination support.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/list_pentest_findings.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#list_pentest_findings)
        """

    def list_pentest_integrated_resources(
        self, **kwargs: Unpack[ListPentestIntegratedResourcesInputTypeDef]
    ) -> ListPentestIntegratedResourcesOutputTypeDef:
        """
        Lists the integrated resources for an Environment.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/list_pentest_integrated_resources.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#list_pentest_integrated_resources)
        """

    def list_pentest_job_tasks(
        self, **kwargs: Unpack[ListPentestJobTasksInputTypeDef]
    ) -> ListPentestJobTasksOutputTypeDef:
        """
        Lists tasks associated with a specific pentest job.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/list_pentest_job_tasks.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#list_pentest_job_tasks)
        """

    def list_pentest_jobs(
        self, **kwargs: Unpack[ListPentestJobsInputTypeDef]
    ) -> ListPentestJobsOutputTypeDef:
        """
        Lists penetration test jobs associated with a penetration test.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/list_pentest_jobs.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#list_pentest_jobs)
        """

    def list_pentest_threat_model_runs(
        self, **kwargs: Unpack[ListPentestThreatModelRunsInputTypeDef]
    ) -> ListPentestThreatModelRunsOutputTypeDef:
        """
        Lists pentest threat model runs for a pentest.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/list_pentest_threat_model_runs.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#list_pentest_threat_model_runs)
        """

    def list_pentest_threats(
        self, **kwargs: Unpack[ListPentestThreatsInputTypeDef]
    ) -> ListPentestThreatsOutputTypeDef:
        """
        Lists the threats from a pentest threat model run.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/list_pentest_threats.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#list_pentest_threats)
        """

    def list_pentests(
        self, **kwargs: Unpack[ListPentestsInputTypeDef]
    ) -> ListPentestsOutputTypeDef:
        """
        Lists penetration tests in an Environment.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/list_pentests.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#list_pentests)
        """

    def list_supply_chain_policies(
        self, **kwargs: Unpack[ListSupplyChainPoliciesRequestTypeDef]
    ) -> ListSupplyChainPoliciesResponseTypeDef:
        """
        Lists customer-managed and service-managed policies visible to the calling
        account in the current Region.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/list_supply_chain_policies.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#list_supply_chain_policies)
        """

    def list_supply_chain_policy_exceptions(
        self, **kwargs: Unpack[ListSupplyChainPolicyExceptionsRequestTypeDef]
    ) -> ListSupplyChainPolicyExceptionsResponseTypeDef:
        """
        Lists policy exceptions owned by the calling account in the current Region.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/list_supply_chain_policy_exceptions.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#list_supply_chain_policy_exceptions)
        """

    def list_tags_for_resource(
        self, **kwargs: Unpack[ListTagsForResourceInputTypeDef]
    ) -> ListTagsForResourceOutputTypeDef:
        """
        Returns the tags on a Continuum resource.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/list_tags_for_resource.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#list_tags_for_resource)
        """

    def list_target_domains(
        self, **kwargs: Unpack[ListTargetDomainsInputTypeDef]
    ) -> ListTargetDomainsOutputTypeDef:
        """
        Lists target domains.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/list_target_domains.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#list_target_domains)
        """

    def put_resource_policy(
        self, **kwargs: Unpack[PutResourcePolicyInputTypeDef]
    ) -> PutResourcePolicyOutputTypeDef:
        """
        Creates or replaces the resource policy attached to a Continuum resource.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/put_resource_policy.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#put_resource_policy)
        """

    def start_integration_authorization(
        self, **kwargs: Unpack[StartIntegrationAuthorizationInputTypeDef]
    ) -> StartIntegrationAuthorizationOutputTypeDef:
        """
        Starts an OAuth authorization for a new integration and returns the values the
        caller sends to the provider's authorization endpoint.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/start_integration_authorization.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#start_integration_authorization)
        """

    def start_pentest_code_remediation(
        self, **kwargs: Unpack[StartPentestCodeRemediationInputTypeDef]
    ) -> dict[str, Any]:
        """
        Start code remediation for the findings.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/start_pentest_code_remediation.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#start_pentest_code_remediation)
        """

    def start_pentest_job(
        self, **kwargs: Unpack[StartPentestJobInputTypeDef]
    ) -> StartPentestJobOutputTypeDef:
        """
        Initiates the execution of a penetration test.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/start_pentest_job.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#start_pentest_job)
        """

    def start_pentest_threat_model_run(
        self, **kwargs: Unpack[StartPentestThreatModelRunInputTypeDef]
    ) -> StartPentestThreatModelRunOutputTypeDef:
        """
        Starts a threat model run for a pentest.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/start_pentest_threat_model_run.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#start_pentest_threat_model_run)
        """

    def stop_pentest_job(self, **kwargs: Unpack[StopPentestJobInputTypeDef]) -> dict[str, Any]:
        """
        Stops the execution of a running penetration test.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/stop_pentest_job.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#stop_pentest_job)
        """

    def stop_pentest_threat_model_run(
        self, **kwargs: Unpack[StopPentestThreatModelRunInputTypeDef]
    ) -> dict[str, Any]:
        """
        Stops a running pentest threat model run.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/stop_pentest_threat_model_run.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#stop_pentest_threat_model_run)
        """

    def tag_resource(self, **kwargs: Unpack[TagResourceInputTypeDef]) -> dict[str, Any]:
        """
        Adds tags to a Continuum resource, or changes the values of tags that it
        already has.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/tag_resource.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#tag_resource)
        """

    def untag_resource(self, **kwargs: Unpack[UntagResourceInputTypeDef]) -> dict[str, Any]:
        """
        Removes tags from a Continuum resource.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/untag_resource.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#untag_resource)
        """

    def update_collector(
        self, **kwargs: Unpack[UpdateCollectorInputTypeDef]
    ) -> UpdateCollectorOutputTypeDef:
        """
        Updates the customer-controlled mutable properties of a Collector.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/update_collector.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#update_collector)
        """

    def update_environment(
        self, **kwargs: Unpack[UpdateEnvironmentInputTypeDef]
    ) -> UpdateEnvironmentOutputTypeDef:
        """
        Updates the customer-controlled mutable properties of an environment.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/update_environment.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#update_environment)
        """

    def update_integration(
        self, **kwargs: Unpack[UpdateIntegrationInputTypeDef]
    ) -> UpdateIntegrationOutputTypeDef:
        """
        Rotates the credentials used by an Amazon S3 integration.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/update_integration.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#update_integration)
        """

    def update_pentest(
        self, **kwargs: Unpack[UpdatePentestInputTypeDef]
    ) -> UpdatePentestOutputTypeDef:
        """
        Updates an existing penetration test with new configuration or settings.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/update_pentest.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#update_pentest)
        """

    def update_pentest_finding(
        self, **kwargs: Unpack[UpdatePentestFindingInputTypeDef]
    ) -> dict[str, Any]:
        """
        Updates an existing security finding with new details or status.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/update_pentest_finding.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#update_pentest_finding)
        """

    def update_pentest_integrated_resources(
        self, **kwargs: Unpack[UpdatePentestIntegratedResourcesInputTypeDef]
    ) -> dict[str, Any]:
        """
        Updates the integrated resources for an Environment.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/update_pentest_integrated_resources.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#update_pentest_integrated_resources)
        """

    def update_supply_chain_policy(
        self, **kwargs: Unpack[UpdateSupplyChainPolicyRequestTypeDef]
    ) -> UpdateSupplyChainPolicyResponseTypeDef:
        """
        Updates an existing policy.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/update_supply_chain_policy.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#update_supply_chain_policy)
        """

    def update_supply_chain_policy_exception(
        self, **kwargs: Unpack[UpdateSupplyChainPolicyExceptionRequestTypeDef]
    ) -> UpdateSupplyChainPolicyExceptionResponseTypeDef:
        """
        Replaces the mutable fields of an active policy exception: the rules it
        suppresses, the package it applies to, the justification, and the expiry time.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/update_supply_chain_policy_exception.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#update_supply_chain_policy_exception)
        """

    def update_target_domain(
        self, **kwargs: Unpack[UpdateTargetDomainInputTypeDef]
    ) -> UpdateTargetDomainOutputTypeDef:
        """
        Updates a target domain record.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/update_target_domain.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#update_target_domain)
        """

    def verify_target_domain(
        self, **kwargs: Unpack[VerifyTargetDomainInputTypeDef]
    ) -> VerifyTargetDomainOutputTypeDef:
        """
        Verify ownership for a registered target domain.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/verify_target_domain.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#verify_target_domain)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_associated_collectors"]
    ) -> ListAssociatedCollectorsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_associated_environments"]
    ) -> ListAssociatedEnvironmentsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_code_findings"]
    ) -> ListCodeFindingsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_code_issue_artifacts"]
    ) -> ListCodeIssueArtifactsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_code_issues"]
    ) -> ListCodeIssuesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_code_scans"]
    ) -> ListCodeScansPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_decision_evidence"]
    ) -> ListDecisionEvidencePaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_environments"]
    ) -> ListEnvironmentsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_integrations"]
    ) -> ListIntegrationsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_package_decisions"]
    ) -> ListPackageDecisionsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_pentest_actor_messages"]
    ) -> ListPentestActorMessagesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_pentest_discovered_endpoints"]
    ) -> ListPentestDiscoveredEndpointsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_pentest_findings"]
    ) -> ListPentestFindingsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_pentest_integrated_resources"]
    ) -> ListPentestIntegratedResourcesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_pentest_job_tasks"]
    ) -> ListPentestJobTasksPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_pentest_jobs"]
    ) -> ListPentestJobsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_pentest_threat_model_runs"]
    ) -> ListPentestThreatModelRunsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_pentest_threats"]
    ) -> ListPentestThreatsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_pentests"]
    ) -> ListPentestsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_supply_chain_policies"]
    ) -> ListSupplyChainPoliciesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_supply_chain_policy_exceptions"]
    ) -> ListSupplyChainPolicyExceptionsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_target_domains"]
    ) -> ListTargetDomainsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#get_paginator)
        """

    def get_waiter(  # type: ignore[override]
        self, waiter_name: Literal["code_scan_succeeded"]
    ) -> CodeScanSucceededWaiter:
        """
        Returns an object that can wait for some condition.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/client/get_waiter.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/client/#get_waiter)
        """
