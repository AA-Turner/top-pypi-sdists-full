"""
Type annotations for context service client paginators.

[Documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/paginators/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from boto3.session import Session

    from types_boto3_context.client import ContextClient
    from types_boto3_context.paginator import (
        ListAgentContextsPaginator,
        ListChangeSetOperationsPaginator,
        ListChangeSetsPaginator,
        ListConnectionsPaginator,
        ListCurationPoliciesPaginator,
        ListCurationProposalsPaginator,
        ListOntologiesPaginator,
        ListOntologyInductionsPaginator,
        ListTasksPaginator,
        SearchAgentContextPaginator,
        TraverseAgentContextPaginator,
    )

    session = Session()
    client: ContextClient = session.client("context")

    list_agent_contexts_paginator: ListAgentContextsPaginator = client.get_paginator("list_agent_contexts")
    list_change_set_operations_paginator: ListChangeSetOperationsPaginator = client.get_paginator("list_change_set_operations")
    list_change_sets_paginator: ListChangeSetsPaginator = client.get_paginator("list_change_sets")
    list_connections_paginator: ListConnectionsPaginator = client.get_paginator("list_connections")
    list_curation_policies_paginator: ListCurationPoliciesPaginator = client.get_paginator("list_curation_policies")
    list_curation_proposals_paginator: ListCurationProposalsPaginator = client.get_paginator("list_curation_proposals")
    list_ontologies_paginator: ListOntologiesPaginator = client.get_paginator("list_ontologies")
    list_ontology_inductions_paginator: ListOntologyInductionsPaginator = client.get_paginator("list_ontology_inductions")
    list_tasks_paginator: ListTasksPaginator = client.get_paginator("list_tasks")
    search_agent_context_paginator: SearchAgentContextPaginator = client.get_paginator("search_agent_context")
    traverse_agent_context_paginator: TraverseAgentContextPaginator = client.get_paginator("traverse_agent_context")
    ```
"""

from __future__ import annotations

import sys
from typing import TYPE_CHECKING

from botocore.paginate import PageIterator, Paginator

from .type_defs import (
    ListAgentContextsRequestPaginateTypeDef,
    ListAgentContextsResponseTypeDef,
    ListChangeSetOperationsRequestPaginateTypeDef,
    ListChangeSetOperationsResponseTypeDef,
    ListChangeSetsRequestPaginateTypeDef,
    ListChangeSetsResponseTypeDef,
    ListConnectionsRequestPaginateTypeDef,
    ListConnectionsResponseTypeDef,
    ListCurationPoliciesRequestPaginateTypeDef,
    ListCurationPoliciesResponseTypeDef,
    ListCurationProposalsRequestPaginateTypeDef,
    ListCurationProposalsResponseTypeDef,
    ListOntologiesRequestPaginateTypeDef,
    ListOntologiesResponseTypeDef,
    ListOntologyInductionsRequestPaginateTypeDef,
    ListOntologyInductionsResponseTypeDef,
    ListTasksRequestPaginateTypeDef,
    ListTasksResponseTypeDef,
    SearchAgentContextRequestPaginateTypeDef,
    SearchAgentContextResponseTypeDef,
    TraverseAgentContextRequestPaginateTypeDef,
    TraverseAgentContextResponseTypeDef,
)

if sys.version_info >= (3, 12):
    from typing import Unpack
else:
    from typing_extensions import Unpack


__all__ = (
    "ListAgentContextsPaginator",
    "ListChangeSetOperationsPaginator",
    "ListChangeSetsPaginator",
    "ListConnectionsPaginator",
    "ListCurationPoliciesPaginator",
    "ListCurationProposalsPaginator",
    "ListOntologiesPaginator",
    "ListOntologyInductionsPaginator",
    "ListTasksPaginator",
    "SearchAgentContextPaginator",
    "TraverseAgentContextPaginator",
)


if TYPE_CHECKING:
    _ListAgentContextsPaginatorBase = Paginator[ListAgentContextsResponseTypeDef]
else:
    _ListAgentContextsPaginatorBase = Paginator  # type: ignore[assignment]


class ListAgentContextsPaginator(_ListAgentContextsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/paginator/ListAgentContexts.html#Context.Paginator.ListAgentContexts)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/paginators/#listagentcontextspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListAgentContextsRequestPaginateTypeDef]
    ) -> PageIterator[ListAgentContextsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/paginator/ListAgentContexts.html#Context.Paginator.ListAgentContexts.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/paginators/#listagentcontextspaginator)
        """


if TYPE_CHECKING:
    _ListChangeSetOperationsPaginatorBase = Paginator[ListChangeSetOperationsResponseTypeDef]
else:
    _ListChangeSetOperationsPaginatorBase = Paginator  # type: ignore[assignment]


class ListChangeSetOperationsPaginator(_ListChangeSetOperationsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/paginator/ListChangeSetOperations.html#Context.Paginator.ListChangeSetOperations)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/paginators/#listchangesetoperationspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListChangeSetOperationsRequestPaginateTypeDef]
    ) -> PageIterator[ListChangeSetOperationsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/paginator/ListChangeSetOperations.html#Context.Paginator.ListChangeSetOperations.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/paginators/#listchangesetoperationspaginator)
        """


if TYPE_CHECKING:
    _ListChangeSetsPaginatorBase = Paginator[ListChangeSetsResponseTypeDef]
else:
    _ListChangeSetsPaginatorBase = Paginator  # type: ignore[assignment]


class ListChangeSetsPaginator(_ListChangeSetsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/paginator/ListChangeSets.html#Context.Paginator.ListChangeSets)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/paginators/#listchangesetspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListChangeSetsRequestPaginateTypeDef]
    ) -> PageIterator[ListChangeSetsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/paginator/ListChangeSets.html#Context.Paginator.ListChangeSets.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/paginators/#listchangesetspaginator)
        """


if TYPE_CHECKING:
    _ListConnectionsPaginatorBase = Paginator[ListConnectionsResponseTypeDef]
else:
    _ListConnectionsPaginatorBase = Paginator  # type: ignore[assignment]


class ListConnectionsPaginator(_ListConnectionsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/paginator/ListConnections.html#Context.Paginator.ListConnections)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/paginators/#listconnectionspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListConnectionsRequestPaginateTypeDef]
    ) -> PageIterator[ListConnectionsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/paginator/ListConnections.html#Context.Paginator.ListConnections.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/paginators/#listconnectionspaginator)
        """


if TYPE_CHECKING:
    _ListCurationPoliciesPaginatorBase = Paginator[ListCurationPoliciesResponseTypeDef]
else:
    _ListCurationPoliciesPaginatorBase = Paginator  # type: ignore[assignment]


class ListCurationPoliciesPaginator(_ListCurationPoliciesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/paginator/ListCurationPolicies.html#Context.Paginator.ListCurationPolicies)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/paginators/#listcurationpoliciespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListCurationPoliciesRequestPaginateTypeDef]
    ) -> PageIterator[ListCurationPoliciesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/paginator/ListCurationPolicies.html#Context.Paginator.ListCurationPolicies.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/paginators/#listcurationpoliciespaginator)
        """


if TYPE_CHECKING:
    _ListCurationProposalsPaginatorBase = Paginator[ListCurationProposalsResponseTypeDef]
else:
    _ListCurationProposalsPaginatorBase = Paginator  # type: ignore[assignment]


class ListCurationProposalsPaginator(_ListCurationProposalsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/paginator/ListCurationProposals.html#Context.Paginator.ListCurationProposals)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/paginators/#listcurationproposalspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListCurationProposalsRequestPaginateTypeDef]
    ) -> PageIterator[ListCurationProposalsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/paginator/ListCurationProposals.html#Context.Paginator.ListCurationProposals.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/paginators/#listcurationproposalspaginator)
        """


if TYPE_CHECKING:
    _ListOntologiesPaginatorBase = Paginator[ListOntologiesResponseTypeDef]
else:
    _ListOntologiesPaginatorBase = Paginator  # type: ignore[assignment]


class ListOntologiesPaginator(_ListOntologiesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/paginator/ListOntologies.html#Context.Paginator.ListOntologies)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/paginators/#listontologiespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListOntologiesRequestPaginateTypeDef]
    ) -> PageIterator[ListOntologiesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/paginator/ListOntologies.html#Context.Paginator.ListOntologies.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/paginators/#listontologiespaginator)
        """


if TYPE_CHECKING:
    _ListOntologyInductionsPaginatorBase = Paginator[ListOntologyInductionsResponseTypeDef]
else:
    _ListOntologyInductionsPaginatorBase = Paginator  # type: ignore[assignment]


class ListOntologyInductionsPaginator(_ListOntologyInductionsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/paginator/ListOntologyInductions.html#Context.Paginator.ListOntologyInductions)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/paginators/#listontologyinductionspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListOntologyInductionsRequestPaginateTypeDef]
    ) -> PageIterator[ListOntologyInductionsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/paginator/ListOntologyInductions.html#Context.Paginator.ListOntologyInductions.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/paginators/#listontologyinductionspaginator)
        """


if TYPE_CHECKING:
    _ListTasksPaginatorBase = Paginator[ListTasksResponseTypeDef]
else:
    _ListTasksPaginatorBase = Paginator  # type: ignore[assignment]


class ListTasksPaginator(_ListTasksPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/paginator/ListTasks.html#Context.Paginator.ListTasks)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/paginators/#listtaskspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListTasksRequestPaginateTypeDef]
    ) -> PageIterator[ListTasksResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/paginator/ListTasks.html#Context.Paginator.ListTasks.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/paginators/#listtaskspaginator)
        """


if TYPE_CHECKING:
    _SearchAgentContextPaginatorBase = Paginator[SearchAgentContextResponseTypeDef]
else:
    _SearchAgentContextPaginatorBase = Paginator  # type: ignore[assignment]


class SearchAgentContextPaginator(_SearchAgentContextPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/paginator/SearchAgentContext.html#Context.Paginator.SearchAgentContext)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/paginators/#searchagentcontextpaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[SearchAgentContextRequestPaginateTypeDef]
    ) -> PageIterator[SearchAgentContextResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/paginator/SearchAgentContext.html#Context.Paginator.SearchAgentContext.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/paginators/#searchagentcontextpaginator)
        """


if TYPE_CHECKING:
    _TraverseAgentContextPaginatorBase = Paginator[TraverseAgentContextResponseTypeDef]
else:
    _TraverseAgentContextPaginatorBase = Paginator  # type: ignore[assignment]


class TraverseAgentContextPaginator(_TraverseAgentContextPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/paginator/TraverseAgentContext.html#Context.Paginator.TraverseAgentContext)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/paginators/#traverseagentcontextpaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[TraverseAgentContextRequestPaginateTypeDef]
    ) -> PageIterator[TraverseAgentContextResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/paginator/TraverseAgentContext.html#Context.Paginator.TraverseAgentContext.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/paginators/#traverseagentcontextpaginator)
        """
