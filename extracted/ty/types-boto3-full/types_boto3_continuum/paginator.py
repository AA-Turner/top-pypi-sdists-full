"""
Type annotations for continuum service client paginators.

[Documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/paginators/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from boto3.session import Session

    from types_boto3_continuum.client import ContinuumClient
    from types_boto3_continuum.paginator import (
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
        ListPentestJobTasksPaginator,
        ListPentestJobsPaginator,
        ListPentestThreatModelRunsPaginator,
        ListPentestThreatsPaginator,
        ListPentestsPaginator,
        ListSupplyChainPoliciesPaginator,
        ListSupplyChainPolicyExceptionsPaginator,
        ListTargetDomainsPaginator,
    )

    session = Session()
    client: ContinuumClient = session.client("continuum")

    list_associated_collectors_paginator: ListAssociatedCollectorsPaginator = client.get_paginator("list_associated_collectors")
    list_associated_environments_paginator: ListAssociatedEnvironmentsPaginator = client.get_paginator("list_associated_environments")
    list_code_findings_paginator: ListCodeFindingsPaginator = client.get_paginator("list_code_findings")
    list_code_issue_artifacts_paginator: ListCodeIssueArtifactsPaginator = client.get_paginator("list_code_issue_artifacts")
    list_code_issues_paginator: ListCodeIssuesPaginator = client.get_paginator("list_code_issues")
    list_code_scans_paginator: ListCodeScansPaginator = client.get_paginator("list_code_scans")
    list_decision_evidence_paginator: ListDecisionEvidencePaginator = client.get_paginator("list_decision_evidence")
    list_environments_paginator: ListEnvironmentsPaginator = client.get_paginator("list_environments")
    list_integrations_paginator: ListIntegrationsPaginator = client.get_paginator("list_integrations")
    list_package_decisions_paginator: ListPackageDecisionsPaginator = client.get_paginator("list_package_decisions")
    list_pentest_actor_messages_paginator: ListPentestActorMessagesPaginator = client.get_paginator("list_pentest_actor_messages")
    list_pentest_discovered_endpoints_paginator: ListPentestDiscoveredEndpointsPaginator = client.get_paginator("list_pentest_discovered_endpoints")
    list_pentest_findings_paginator: ListPentestFindingsPaginator = client.get_paginator("list_pentest_findings")
    list_pentest_integrated_resources_paginator: ListPentestIntegratedResourcesPaginator = client.get_paginator("list_pentest_integrated_resources")
    list_pentest_job_tasks_paginator: ListPentestJobTasksPaginator = client.get_paginator("list_pentest_job_tasks")
    list_pentest_jobs_paginator: ListPentestJobsPaginator = client.get_paginator("list_pentest_jobs")
    list_pentest_threat_model_runs_paginator: ListPentestThreatModelRunsPaginator = client.get_paginator("list_pentest_threat_model_runs")
    list_pentest_threats_paginator: ListPentestThreatsPaginator = client.get_paginator("list_pentest_threats")
    list_pentests_paginator: ListPentestsPaginator = client.get_paginator("list_pentests")
    list_supply_chain_policies_paginator: ListSupplyChainPoliciesPaginator = client.get_paginator("list_supply_chain_policies")
    list_supply_chain_policy_exceptions_paginator: ListSupplyChainPolicyExceptionsPaginator = client.get_paginator("list_supply_chain_policy_exceptions")
    list_target_domains_paginator: ListTargetDomainsPaginator = client.get_paginator("list_target_domains")
    ```
"""

from __future__ import annotations

import sys
from typing import TYPE_CHECKING

from botocore.paginate import PageIterator, Paginator

from .type_defs import (
    ListAssociatedCollectorsInputPaginateTypeDef,
    ListAssociatedCollectorsOutputTypeDef,
    ListAssociatedEnvironmentsInputPaginateTypeDef,
    ListAssociatedEnvironmentsOutputTypeDef,
    ListCodeFindingsInputPaginateTypeDef,
    ListCodeFindingsOutputTypeDef,
    ListCodeIssueArtifactsInputPaginateTypeDef,
    ListCodeIssueArtifactsOutputTypeDef,
    ListCodeIssuesInputPaginateTypeDef,
    ListCodeIssuesOutputTypeDef,
    ListCodeScansInputPaginateTypeDef,
    ListCodeScansOutputTypeDef,
    ListDecisionEvidenceRequestPaginateTypeDef,
    ListDecisionEvidenceResponseTypeDef,
    ListEnvironmentsInputPaginateTypeDef,
    ListEnvironmentsOutputTypeDef,
    ListIntegrationsInputPaginateTypeDef,
    ListIntegrationsOutputTypeDef,
    ListPackageDecisionsRequestPaginateTypeDef,
    ListPackageDecisionsResponseTypeDef,
    ListPentestActorMessagesInputPaginateTypeDef,
    ListPentestActorMessagesOutputTypeDef,
    ListPentestDiscoveredEndpointsInputPaginateTypeDef,
    ListPentestDiscoveredEndpointsOutputTypeDef,
    ListPentestFindingsInputPaginateTypeDef,
    ListPentestFindingsOutputTypeDef,
    ListPentestIntegratedResourcesInputPaginateTypeDef,
    ListPentestIntegratedResourcesOutputTypeDef,
    ListPentestJobsInputPaginateTypeDef,
    ListPentestJobsOutputTypeDef,
    ListPentestJobTasksInputPaginateTypeDef,
    ListPentestJobTasksOutputTypeDef,
    ListPentestsInputPaginateTypeDef,
    ListPentestsOutputTypeDef,
    ListPentestThreatModelRunsInputPaginateTypeDef,
    ListPentestThreatModelRunsOutputTypeDef,
    ListPentestThreatsInputPaginateTypeDef,
    ListPentestThreatsOutputTypeDef,
    ListSupplyChainPoliciesRequestPaginateTypeDef,
    ListSupplyChainPoliciesResponseTypeDef,
    ListSupplyChainPolicyExceptionsRequestPaginateTypeDef,
    ListSupplyChainPolicyExceptionsResponseTypeDef,
    ListTargetDomainsInputPaginateTypeDef,
    ListTargetDomainsOutputTypeDef,
)

if sys.version_info >= (3, 12):
    from typing import Unpack
else:
    from typing_extensions import Unpack


__all__ = (
    "ListAssociatedCollectorsPaginator",
    "ListAssociatedEnvironmentsPaginator",
    "ListCodeFindingsPaginator",
    "ListCodeIssueArtifactsPaginator",
    "ListCodeIssuesPaginator",
    "ListCodeScansPaginator",
    "ListDecisionEvidencePaginator",
    "ListEnvironmentsPaginator",
    "ListIntegrationsPaginator",
    "ListPackageDecisionsPaginator",
    "ListPentestActorMessagesPaginator",
    "ListPentestDiscoveredEndpointsPaginator",
    "ListPentestFindingsPaginator",
    "ListPentestIntegratedResourcesPaginator",
    "ListPentestJobTasksPaginator",
    "ListPentestJobsPaginator",
    "ListPentestThreatModelRunsPaginator",
    "ListPentestThreatsPaginator",
    "ListPentestsPaginator",
    "ListSupplyChainPoliciesPaginator",
    "ListSupplyChainPolicyExceptionsPaginator",
    "ListTargetDomainsPaginator",
)


if TYPE_CHECKING:
    _ListAssociatedCollectorsPaginatorBase = Paginator[ListAssociatedCollectorsOutputTypeDef]
else:
    _ListAssociatedCollectorsPaginatorBase = Paginator  # type: ignore[assignment]


class ListAssociatedCollectorsPaginator(_ListAssociatedCollectorsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/paginator/ListAssociatedCollectors.html#Continuum.Paginator.ListAssociatedCollectors)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/paginators/#listassociatedcollectorspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListAssociatedCollectorsInputPaginateTypeDef]
    ) -> PageIterator[ListAssociatedCollectorsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/paginator/ListAssociatedCollectors.html#Continuum.Paginator.ListAssociatedCollectors.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/paginators/#listassociatedcollectorspaginator)
        """


if TYPE_CHECKING:
    _ListAssociatedEnvironmentsPaginatorBase = Paginator[ListAssociatedEnvironmentsOutputTypeDef]
else:
    _ListAssociatedEnvironmentsPaginatorBase = Paginator  # type: ignore[assignment]


class ListAssociatedEnvironmentsPaginator(_ListAssociatedEnvironmentsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/paginator/ListAssociatedEnvironments.html#Continuum.Paginator.ListAssociatedEnvironments)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/paginators/#listassociatedenvironmentspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListAssociatedEnvironmentsInputPaginateTypeDef]
    ) -> PageIterator[ListAssociatedEnvironmentsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/paginator/ListAssociatedEnvironments.html#Continuum.Paginator.ListAssociatedEnvironments.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/paginators/#listassociatedenvironmentspaginator)
        """


if TYPE_CHECKING:
    _ListCodeFindingsPaginatorBase = Paginator[ListCodeFindingsOutputTypeDef]
else:
    _ListCodeFindingsPaginatorBase = Paginator  # type: ignore[assignment]


class ListCodeFindingsPaginator(_ListCodeFindingsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/paginator/ListCodeFindings.html#Continuum.Paginator.ListCodeFindings)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/paginators/#listcodefindingspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListCodeFindingsInputPaginateTypeDef]
    ) -> PageIterator[ListCodeFindingsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/paginator/ListCodeFindings.html#Continuum.Paginator.ListCodeFindings.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/paginators/#listcodefindingspaginator)
        """


if TYPE_CHECKING:
    _ListCodeIssueArtifactsPaginatorBase = Paginator[ListCodeIssueArtifactsOutputTypeDef]
else:
    _ListCodeIssueArtifactsPaginatorBase = Paginator  # type: ignore[assignment]


class ListCodeIssueArtifactsPaginator(_ListCodeIssueArtifactsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/paginator/ListCodeIssueArtifacts.html#Continuum.Paginator.ListCodeIssueArtifacts)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/paginators/#listcodeissueartifactspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListCodeIssueArtifactsInputPaginateTypeDef]
    ) -> PageIterator[ListCodeIssueArtifactsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/paginator/ListCodeIssueArtifacts.html#Continuum.Paginator.ListCodeIssueArtifacts.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/paginators/#listcodeissueartifactspaginator)
        """


if TYPE_CHECKING:
    _ListCodeIssuesPaginatorBase = Paginator[ListCodeIssuesOutputTypeDef]
else:
    _ListCodeIssuesPaginatorBase = Paginator  # type: ignore[assignment]


class ListCodeIssuesPaginator(_ListCodeIssuesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/paginator/ListCodeIssues.html#Continuum.Paginator.ListCodeIssues)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/paginators/#listcodeissuespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListCodeIssuesInputPaginateTypeDef]
    ) -> PageIterator[ListCodeIssuesOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/paginator/ListCodeIssues.html#Continuum.Paginator.ListCodeIssues.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/paginators/#listcodeissuespaginator)
        """


if TYPE_CHECKING:
    _ListCodeScansPaginatorBase = Paginator[ListCodeScansOutputTypeDef]
else:
    _ListCodeScansPaginatorBase = Paginator  # type: ignore[assignment]


class ListCodeScansPaginator(_ListCodeScansPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/paginator/ListCodeScans.html#Continuum.Paginator.ListCodeScans)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/paginators/#listcodescanspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListCodeScansInputPaginateTypeDef]
    ) -> PageIterator[ListCodeScansOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/paginator/ListCodeScans.html#Continuum.Paginator.ListCodeScans.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/paginators/#listcodescanspaginator)
        """


if TYPE_CHECKING:
    _ListDecisionEvidencePaginatorBase = Paginator[ListDecisionEvidenceResponseTypeDef]
else:
    _ListDecisionEvidencePaginatorBase = Paginator  # type: ignore[assignment]


class ListDecisionEvidencePaginator(_ListDecisionEvidencePaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/paginator/ListDecisionEvidence.html#Continuum.Paginator.ListDecisionEvidence)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/paginators/#listdecisionevidencepaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListDecisionEvidenceRequestPaginateTypeDef]
    ) -> PageIterator[ListDecisionEvidenceResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/paginator/ListDecisionEvidence.html#Continuum.Paginator.ListDecisionEvidence.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/paginators/#listdecisionevidencepaginator)
        """


if TYPE_CHECKING:
    _ListEnvironmentsPaginatorBase = Paginator[ListEnvironmentsOutputTypeDef]
else:
    _ListEnvironmentsPaginatorBase = Paginator  # type: ignore[assignment]


class ListEnvironmentsPaginator(_ListEnvironmentsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/paginator/ListEnvironments.html#Continuum.Paginator.ListEnvironments)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/paginators/#listenvironmentspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListEnvironmentsInputPaginateTypeDef]
    ) -> PageIterator[ListEnvironmentsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/paginator/ListEnvironments.html#Continuum.Paginator.ListEnvironments.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/paginators/#listenvironmentspaginator)
        """


if TYPE_CHECKING:
    _ListIntegrationsPaginatorBase = Paginator[ListIntegrationsOutputTypeDef]
else:
    _ListIntegrationsPaginatorBase = Paginator  # type: ignore[assignment]


class ListIntegrationsPaginator(_ListIntegrationsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/paginator/ListIntegrations.html#Continuum.Paginator.ListIntegrations)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/paginators/#listintegrationspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListIntegrationsInputPaginateTypeDef]
    ) -> PageIterator[ListIntegrationsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/paginator/ListIntegrations.html#Continuum.Paginator.ListIntegrations.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/paginators/#listintegrationspaginator)
        """


if TYPE_CHECKING:
    _ListPackageDecisionsPaginatorBase = Paginator[ListPackageDecisionsResponseTypeDef]
else:
    _ListPackageDecisionsPaginatorBase = Paginator  # type: ignore[assignment]


class ListPackageDecisionsPaginator(_ListPackageDecisionsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/paginator/ListPackageDecisions.html#Continuum.Paginator.ListPackageDecisions)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/paginators/#listpackagedecisionspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListPackageDecisionsRequestPaginateTypeDef]
    ) -> PageIterator[ListPackageDecisionsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/paginator/ListPackageDecisions.html#Continuum.Paginator.ListPackageDecisions.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/paginators/#listpackagedecisionspaginator)
        """


if TYPE_CHECKING:
    _ListPentestActorMessagesPaginatorBase = Paginator[ListPentestActorMessagesOutputTypeDef]
else:
    _ListPentestActorMessagesPaginatorBase = Paginator  # type: ignore[assignment]


class ListPentestActorMessagesPaginator(_ListPentestActorMessagesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/paginator/ListPentestActorMessages.html#Continuum.Paginator.ListPentestActorMessages)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/paginators/#listpentestactormessagespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListPentestActorMessagesInputPaginateTypeDef]
    ) -> PageIterator[ListPentestActorMessagesOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/paginator/ListPentestActorMessages.html#Continuum.Paginator.ListPentestActorMessages.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/paginators/#listpentestactormessagespaginator)
        """


if TYPE_CHECKING:
    _ListPentestDiscoveredEndpointsPaginatorBase = Paginator[
        ListPentestDiscoveredEndpointsOutputTypeDef
    ]
else:
    _ListPentestDiscoveredEndpointsPaginatorBase = Paginator  # type: ignore[assignment]


class ListPentestDiscoveredEndpointsPaginator(_ListPentestDiscoveredEndpointsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/paginator/ListPentestDiscoveredEndpoints.html#Continuum.Paginator.ListPentestDiscoveredEndpoints)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/paginators/#listpentestdiscoveredendpointspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListPentestDiscoveredEndpointsInputPaginateTypeDef]
    ) -> PageIterator[ListPentestDiscoveredEndpointsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/paginator/ListPentestDiscoveredEndpoints.html#Continuum.Paginator.ListPentestDiscoveredEndpoints.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/paginators/#listpentestdiscoveredendpointspaginator)
        """


if TYPE_CHECKING:
    _ListPentestFindingsPaginatorBase = Paginator[ListPentestFindingsOutputTypeDef]
else:
    _ListPentestFindingsPaginatorBase = Paginator  # type: ignore[assignment]


class ListPentestFindingsPaginator(_ListPentestFindingsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/paginator/ListPentestFindings.html#Continuum.Paginator.ListPentestFindings)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/paginators/#listpentestfindingspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListPentestFindingsInputPaginateTypeDef]
    ) -> PageIterator[ListPentestFindingsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/paginator/ListPentestFindings.html#Continuum.Paginator.ListPentestFindings.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/paginators/#listpentestfindingspaginator)
        """


if TYPE_CHECKING:
    _ListPentestIntegratedResourcesPaginatorBase = Paginator[
        ListPentestIntegratedResourcesOutputTypeDef
    ]
else:
    _ListPentestIntegratedResourcesPaginatorBase = Paginator  # type: ignore[assignment]


class ListPentestIntegratedResourcesPaginator(_ListPentestIntegratedResourcesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/paginator/ListPentestIntegratedResources.html#Continuum.Paginator.ListPentestIntegratedResources)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/paginators/#listpentestintegratedresourcespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListPentestIntegratedResourcesInputPaginateTypeDef]
    ) -> PageIterator[ListPentestIntegratedResourcesOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/paginator/ListPentestIntegratedResources.html#Continuum.Paginator.ListPentestIntegratedResources.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/paginators/#listpentestintegratedresourcespaginator)
        """


if TYPE_CHECKING:
    _ListPentestJobTasksPaginatorBase = Paginator[ListPentestJobTasksOutputTypeDef]
else:
    _ListPentestJobTasksPaginatorBase = Paginator  # type: ignore[assignment]


class ListPentestJobTasksPaginator(_ListPentestJobTasksPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/paginator/ListPentestJobTasks.html#Continuum.Paginator.ListPentestJobTasks)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/paginators/#listpentestjobtaskspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListPentestJobTasksInputPaginateTypeDef]
    ) -> PageIterator[ListPentestJobTasksOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/paginator/ListPentestJobTasks.html#Continuum.Paginator.ListPentestJobTasks.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/paginators/#listpentestjobtaskspaginator)
        """


if TYPE_CHECKING:
    _ListPentestJobsPaginatorBase = Paginator[ListPentestJobsOutputTypeDef]
else:
    _ListPentestJobsPaginatorBase = Paginator  # type: ignore[assignment]


class ListPentestJobsPaginator(_ListPentestJobsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/paginator/ListPentestJobs.html#Continuum.Paginator.ListPentestJobs)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/paginators/#listpentestjobspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListPentestJobsInputPaginateTypeDef]
    ) -> PageIterator[ListPentestJobsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/paginator/ListPentestJobs.html#Continuum.Paginator.ListPentestJobs.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/paginators/#listpentestjobspaginator)
        """


if TYPE_CHECKING:
    _ListPentestThreatModelRunsPaginatorBase = Paginator[ListPentestThreatModelRunsOutputTypeDef]
else:
    _ListPentestThreatModelRunsPaginatorBase = Paginator  # type: ignore[assignment]


class ListPentestThreatModelRunsPaginator(_ListPentestThreatModelRunsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/paginator/ListPentestThreatModelRuns.html#Continuum.Paginator.ListPentestThreatModelRuns)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/paginators/#listpentestthreatmodelrunspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListPentestThreatModelRunsInputPaginateTypeDef]
    ) -> PageIterator[ListPentestThreatModelRunsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/paginator/ListPentestThreatModelRuns.html#Continuum.Paginator.ListPentestThreatModelRuns.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/paginators/#listpentestthreatmodelrunspaginator)
        """


if TYPE_CHECKING:
    _ListPentestThreatsPaginatorBase = Paginator[ListPentestThreatsOutputTypeDef]
else:
    _ListPentestThreatsPaginatorBase = Paginator  # type: ignore[assignment]


class ListPentestThreatsPaginator(_ListPentestThreatsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/paginator/ListPentestThreats.html#Continuum.Paginator.ListPentestThreats)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/paginators/#listpentestthreatspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListPentestThreatsInputPaginateTypeDef]
    ) -> PageIterator[ListPentestThreatsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/paginator/ListPentestThreats.html#Continuum.Paginator.ListPentestThreats.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/paginators/#listpentestthreatspaginator)
        """


if TYPE_CHECKING:
    _ListPentestsPaginatorBase = Paginator[ListPentestsOutputTypeDef]
else:
    _ListPentestsPaginatorBase = Paginator  # type: ignore[assignment]


class ListPentestsPaginator(_ListPentestsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/paginator/ListPentests.html#Continuum.Paginator.ListPentests)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/paginators/#listpentestspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListPentestsInputPaginateTypeDef]
    ) -> PageIterator[ListPentestsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/paginator/ListPentests.html#Continuum.Paginator.ListPentests.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/paginators/#listpentestspaginator)
        """


if TYPE_CHECKING:
    _ListSupplyChainPoliciesPaginatorBase = Paginator[ListSupplyChainPoliciesResponseTypeDef]
else:
    _ListSupplyChainPoliciesPaginatorBase = Paginator  # type: ignore[assignment]


class ListSupplyChainPoliciesPaginator(_ListSupplyChainPoliciesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/paginator/ListSupplyChainPolicies.html#Continuum.Paginator.ListSupplyChainPolicies)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/paginators/#listsupplychainpoliciespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListSupplyChainPoliciesRequestPaginateTypeDef]
    ) -> PageIterator[ListSupplyChainPoliciesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/paginator/ListSupplyChainPolicies.html#Continuum.Paginator.ListSupplyChainPolicies.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/paginators/#listsupplychainpoliciespaginator)
        """


if TYPE_CHECKING:
    _ListSupplyChainPolicyExceptionsPaginatorBase = Paginator[
        ListSupplyChainPolicyExceptionsResponseTypeDef
    ]
else:
    _ListSupplyChainPolicyExceptionsPaginatorBase = Paginator  # type: ignore[assignment]


class ListSupplyChainPolicyExceptionsPaginator(_ListSupplyChainPolicyExceptionsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/paginator/ListSupplyChainPolicyExceptions.html#Continuum.Paginator.ListSupplyChainPolicyExceptions)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/paginators/#listsupplychainpolicyexceptionspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListSupplyChainPolicyExceptionsRequestPaginateTypeDef]
    ) -> PageIterator[ListSupplyChainPolicyExceptionsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/paginator/ListSupplyChainPolicyExceptions.html#Continuum.Paginator.ListSupplyChainPolicyExceptions.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/paginators/#listsupplychainpolicyexceptionspaginator)
        """


if TYPE_CHECKING:
    _ListTargetDomainsPaginatorBase = Paginator[ListTargetDomainsOutputTypeDef]
else:
    _ListTargetDomainsPaginatorBase = Paginator  # type: ignore[assignment]


class ListTargetDomainsPaginator(_ListTargetDomainsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/paginator/ListTargetDomains.html#Continuum.Paginator.ListTargetDomains)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/paginators/#listtargetdomainspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListTargetDomainsInputPaginateTypeDef]
    ) -> PageIterator[ListTargetDomainsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/paginator/ListTargetDomains.html#Continuum.Paginator.ListTargetDomains.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/paginators/#listtargetdomainspaginator)
        """
