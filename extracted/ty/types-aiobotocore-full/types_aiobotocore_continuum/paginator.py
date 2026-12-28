"""
Type annotations for continuum service client paginators.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/paginators/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session

    from types_aiobotocore_continuum.client import ContinuumClient
    from types_aiobotocore_continuum.paginator import (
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

    session = get_session()
    with session.create_client("continuum") as client:
        client: ContinuumClient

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
        list_supply_chain_policies_paginator: ListSupplyChainPoliciesPaginator = client.get_paginator("list_supply_chain_policies")
        list_supply_chain_policy_exceptions_paginator: ListSupplyChainPolicyExceptionsPaginator = client.get_paginator("list_supply_chain_policy_exceptions")
    ```
"""

from __future__ import annotations

import sys
from typing import TYPE_CHECKING

from aiobotocore.paginate import AioPageIterator, AioPaginator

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
    ListSupplyChainPoliciesRequestPaginateTypeDef,
    ListSupplyChainPoliciesResponseTypeDef,
    ListSupplyChainPolicyExceptionsRequestPaginateTypeDef,
    ListSupplyChainPolicyExceptionsResponseTypeDef,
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
    "ListSupplyChainPoliciesPaginator",
    "ListSupplyChainPolicyExceptionsPaginator",
)


if TYPE_CHECKING:
    _ListAssociatedCollectorsPaginatorBase = AioPaginator[ListAssociatedCollectorsOutputTypeDef]
else:
    _ListAssociatedCollectorsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListAssociatedCollectorsPaginator(_ListAssociatedCollectorsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/paginator/ListAssociatedCollectors.html#Continuum.Paginator.ListAssociatedCollectors)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/paginators/#listassociatedcollectorspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListAssociatedCollectorsInputPaginateTypeDef]
    ) -> AioPageIterator[ListAssociatedCollectorsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/paginator/ListAssociatedCollectors.html#Continuum.Paginator.ListAssociatedCollectors.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/paginators/#listassociatedcollectorspaginator)
        """


if TYPE_CHECKING:
    _ListAssociatedEnvironmentsPaginatorBase = AioPaginator[ListAssociatedEnvironmentsOutputTypeDef]
else:
    _ListAssociatedEnvironmentsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListAssociatedEnvironmentsPaginator(_ListAssociatedEnvironmentsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/paginator/ListAssociatedEnvironments.html#Continuum.Paginator.ListAssociatedEnvironments)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/paginators/#listassociatedenvironmentspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListAssociatedEnvironmentsInputPaginateTypeDef]
    ) -> AioPageIterator[ListAssociatedEnvironmentsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/paginator/ListAssociatedEnvironments.html#Continuum.Paginator.ListAssociatedEnvironments.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/paginators/#listassociatedenvironmentspaginator)
        """


if TYPE_CHECKING:
    _ListCodeFindingsPaginatorBase = AioPaginator[ListCodeFindingsOutputTypeDef]
else:
    _ListCodeFindingsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListCodeFindingsPaginator(_ListCodeFindingsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/paginator/ListCodeFindings.html#Continuum.Paginator.ListCodeFindings)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/paginators/#listcodefindingspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListCodeFindingsInputPaginateTypeDef]
    ) -> AioPageIterator[ListCodeFindingsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/paginator/ListCodeFindings.html#Continuum.Paginator.ListCodeFindings.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/paginators/#listcodefindingspaginator)
        """


if TYPE_CHECKING:
    _ListCodeIssueArtifactsPaginatorBase = AioPaginator[ListCodeIssueArtifactsOutputTypeDef]
else:
    _ListCodeIssueArtifactsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListCodeIssueArtifactsPaginator(_ListCodeIssueArtifactsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/paginator/ListCodeIssueArtifacts.html#Continuum.Paginator.ListCodeIssueArtifacts)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/paginators/#listcodeissueartifactspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListCodeIssueArtifactsInputPaginateTypeDef]
    ) -> AioPageIterator[ListCodeIssueArtifactsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/paginator/ListCodeIssueArtifacts.html#Continuum.Paginator.ListCodeIssueArtifacts.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/paginators/#listcodeissueartifactspaginator)
        """


if TYPE_CHECKING:
    _ListCodeIssuesPaginatorBase = AioPaginator[ListCodeIssuesOutputTypeDef]
else:
    _ListCodeIssuesPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListCodeIssuesPaginator(_ListCodeIssuesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/paginator/ListCodeIssues.html#Continuum.Paginator.ListCodeIssues)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/paginators/#listcodeissuespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListCodeIssuesInputPaginateTypeDef]
    ) -> AioPageIterator[ListCodeIssuesOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/paginator/ListCodeIssues.html#Continuum.Paginator.ListCodeIssues.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/paginators/#listcodeissuespaginator)
        """


if TYPE_CHECKING:
    _ListCodeScansPaginatorBase = AioPaginator[ListCodeScansOutputTypeDef]
else:
    _ListCodeScansPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListCodeScansPaginator(_ListCodeScansPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/paginator/ListCodeScans.html#Continuum.Paginator.ListCodeScans)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/paginators/#listcodescanspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListCodeScansInputPaginateTypeDef]
    ) -> AioPageIterator[ListCodeScansOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/paginator/ListCodeScans.html#Continuum.Paginator.ListCodeScans.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/paginators/#listcodescanspaginator)
        """


if TYPE_CHECKING:
    _ListDecisionEvidencePaginatorBase = AioPaginator[ListDecisionEvidenceResponseTypeDef]
else:
    _ListDecisionEvidencePaginatorBase = AioPaginator  # type: ignore[assignment]


class ListDecisionEvidencePaginator(_ListDecisionEvidencePaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/paginator/ListDecisionEvidence.html#Continuum.Paginator.ListDecisionEvidence)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/paginators/#listdecisionevidencepaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListDecisionEvidenceRequestPaginateTypeDef]
    ) -> AioPageIterator[ListDecisionEvidenceResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/paginator/ListDecisionEvidence.html#Continuum.Paginator.ListDecisionEvidence.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/paginators/#listdecisionevidencepaginator)
        """


if TYPE_CHECKING:
    _ListEnvironmentsPaginatorBase = AioPaginator[ListEnvironmentsOutputTypeDef]
else:
    _ListEnvironmentsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListEnvironmentsPaginator(_ListEnvironmentsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/paginator/ListEnvironments.html#Continuum.Paginator.ListEnvironments)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/paginators/#listenvironmentspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListEnvironmentsInputPaginateTypeDef]
    ) -> AioPageIterator[ListEnvironmentsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/paginator/ListEnvironments.html#Continuum.Paginator.ListEnvironments.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/paginators/#listenvironmentspaginator)
        """


if TYPE_CHECKING:
    _ListIntegrationsPaginatorBase = AioPaginator[ListIntegrationsOutputTypeDef]
else:
    _ListIntegrationsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListIntegrationsPaginator(_ListIntegrationsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/paginator/ListIntegrations.html#Continuum.Paginator.ListIntegrations)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/paginators/#listintegrationspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListIntegrationsInputPaginateTypeDef]
    ) -> AioPageIterator[ListIntegrationsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/paginator/ListIntegrations.html#Continuum.Paginator.ListIntegrations.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/paginators/#listintegrationspaginator)
        """


if TYPE_CHECKING:
    _ListPackageDecisionsPaginatorBase = AioPaginator[ListPackageDecisionsResponseTypeDef]
else:
    _ListPackageDecisionsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListPackageDecisionsPaginator(_ListPackageDecisionsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/paginator/ListPackageDecisions.html#Continuum.Paginator.ListPackageDecisions)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/paginators/#listpackagedecisionspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListPackageDecisionsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListPackageDecisionsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/paginator/ListPackageDecisions.html#Continuum.Paginator.ListPackageDecisions.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/paginators/#listpackagedecisionspaginator)
        """


if TYPE_CHECKING:
    _ListSupplyChainPoliciesPaginatorBase = AioPaginator[ListSupplyChainPoliciesResponseTypeDef]
else:
    _ListSupplyChainPoliciesPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListSupplyChainPoliciesPaginator(_ListSupplyChainPoliciesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/paginator/ListSupplyChainPolicies.html#Continuum.Paginator.ListSupplyChainPolicies)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/paginators/#listsupplychainpoliciespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListSupplyChainPoliciesRequestPaginateTypeDef]
    ) -> AioPageIterator[ListSupplyChainPoliciesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/paginator/ListSupplyChainPolicies.html#Continuum.Paginator.ListSupplyChainPolicies.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/paginators/#listsupplychainpoliciespaginator)
        """


if TYPE_CHECKING:
    _ListSupplyChainPolicyExceptionsPaginatorBase = AioPaginator[
        ListSupplyChainPolicyExceptionsResponseTypeDef
    ]
else:
    _ListSupplyChainPolicyExceptionsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListSupplyChainPolicyExceptionsPaginator(_ListSupplyChainPolicyExceptionsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/paginator/ListSupplyChainPolicyExceptions.html#Continuum.Paginator.ListSupplyChainPolicyExceptions)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/paginators/#listsupplychainpolicyexceptionspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListSupplyChainPolicyExceptionsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListSupplyChainPolicyExceptionsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/paginator/ListSupplyChainPolicyExceptions.html#Continuum.Paginator.ListSupplyChainPolicyExceptions.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/paginators/#listsupplychainpolicyexceptionspaginator)
        """
