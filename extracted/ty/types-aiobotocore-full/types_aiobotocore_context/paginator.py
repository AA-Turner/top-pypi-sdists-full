"""
Type annotations for context service client paginators.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/paginators/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session

    from types_aiobotocore_context.client import ContextClient
    from types_aiobotocore_context.paginator import (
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

    session = get_session()
    with session.create_client("context") as client:
        client: ContextClient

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

from aiobotocore.paginate import AioPageIterator, AioPaginator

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
    _ListAgentContextsPaginatorBase = AioPaginator[ListAgentContextsResponseTypeDef]
else:
    _ListAgentContextsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListAgentContextsPaginator(_ListAgentContextsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/paginator/ListAgentContexts.html#Context.Paginator.ListAgentContexts)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/paginators/#listagentcontextspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListAgentContextsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListAgentContextsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/paginator/ListAgentContexts.html#Context.Paginator.ListAgentContexts.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/paginators/#listagentcontextspaginator)
        """


if TYPE_CHECKING:
    _ListChangeSetOperationsPaginatorBase = AioPaginator[ListChangeSetOperationsResponseTypeDef]
else:
    _ListChangeSetOperationsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListChangeSetOperationsPaginator(_ListChangeSetOperationsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/paginator/ListChangeSetOperations.html#Context.Paginator.ListChangeSetOperations)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/paginators/#listchangesetoperationspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListChangeSetOperationsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListChangeSetOperationsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/paginator/ListChangeSetOperations.html#Context.Paginator.ListChangeSetOperations.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/paginators/#listchangesetoperationspaginator)
        """


if TYPE_CHECKING:
    _ListChangeSetsPaginatorBase = AioPaginator[ListChangeSetsResponseTypeDef]
else:
    _ListChangeSetsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListChangeSetsPaginator(_ListChangeSetsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/paginator/ListChangeSets.html#Context.Paginator.ListChangeSets)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/paginators/#listchangesetspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListChangeSetsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListChangeSetsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/paginator/ListChangeSets.html#Context.Paginator.ListChangeSets.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/paginators/#listchangesetspaginator)
        """


if TYPE_CHECKING:
    _ListConnectionsPaginatorBase = AioPaginator[ListConnectionsResponseTypeDef]
else:
    _ListConnectionsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListConnectionsPaginator(_ListConnectionsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/paginator/ListConnections.html#Context.Paginator.ListConnections)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/paginators/#listconnectionspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListConnectionsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListConnectionsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/paginator/ListConnections.html#Context.Paginator.ListConnections.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/paginators/#listconnectionspaginator)
        """


if TYPE_CHECKING:
    _ListCurationPoliciesPaginatorBase = AioPaginator[ListCurationPoliciesResponseTypeDef]
else:
    _ListCurationPoliciesPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListCurationPoliciesPaginator(_ListCurationPoliciesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/paginator/ListCurationPolicies.html#Context.Paginator.ListCurationPolicies)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/paginators/#listcurationpoliciespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListCurationPoliciesRequestPaginateTypeDef]
    ) -> AioPageIterator[ListCurationPoliciesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/paginator/ListCurationPolicies.html#Context.Paginator.ListCurationPolicies.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/paginators/#listcurationpoliciespaginator)
        """


if TYPE_CHECKING:
    _ListCurationProposalsPaginatorBase = AioPaginator[ListCurationProposalsResponseTypeDef]
else:
    _ListCurationProposalsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListCurationProposalsPaginator(_ListCurationProposalsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/paginator/ListCurationProposals.html#Context.Paginator.ListCurationProposals)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/paginators/#listcurationproposalspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListCurationProposalsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListCurationProposalsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/paginator/ListCurationProposals.html#Context.Paginator.ListCurationProposals.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/paginators/#listcurationproposalspaginator)
        """


if TYPE_CHECKING:
    _ListOntologiesPaginatorBase = AioPaginator[ListOntologiesResponseTypeDef]
else:
    _ListOntologiesPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListOntologiesPaginator(_ListOntologiesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/paginator/ListOntologies.html#Context.Paginator.ListOntologies)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/paginators/#listontologiespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListOntologiesRequestPaginateTypeDef]
    ) -> AioPageIterator[ListOntologiesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/paginator/ListOntologies.html#Context.Paginator.ListOntologies.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/paginators/#listontologiespaginator)
        """


if TYPE_CHECKING:
    _ListOntologyInductionsPaginatorBase = AioPaginator[ListOntologyInductionsResponseTypeDef]
else:
    _ListOntologyInductionsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListOntologyInductionsPaginator(_ListOntologyInductionsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/paginator/ListOntologyInductions.html#Context.Paginator.ListOntologyInductions)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/paginators/#listontologyinductionspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListOntologyInductionsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListOntologyInductionsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/paginator/ListOntologyInductions.html#Context.Paginator.ListOntologyInductions.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/paginators/#listontologyinductionspaginator)
        """


if TYPE_CHECKING:
    _ListTasksPaginatorBase = AioPaginator[ListTasksResponseTypeDef]
else:
    _ListTasksPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListTasksPaginator(_ListTasksPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/paginator/ListTasks.html#Context.Paginator.ListTasks)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/paginators/#listtaskspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListTasksRequestPaginateTypeDef]
    ) -> AioPageIterator[ListTasksResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/paginator/ListTasks.html#Context.Paginator.ListTasks.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/paginators/#listtaskspaginator)
        """


if TYPE_CHECKING:
    _SearchAgentContextPaginatorBase = AioPaginator[SearchAgentContextResponseTypeDef]
else:
    _SearchAgentContextPaginatorBase = AioPaginator  # type: ignore[assignment]


class SearchAgentContextPaginator(_SearchAgentContextPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/paginator/SearchAgentContext.html#Context.Paginator.SearchAgentContext)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/paginators/#searchagentcontextpaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[SearchAgentContextRequestPaginateTypeDef]
    ) -> AioPageIterator[SearchAgentContextResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/paginator/SearchAgentContext.html#Context.Paginator.SearchAgentContext.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/paginators/#searchagentcontextpaginator)
        """


if TYPE_CHECKING:
    _TraverseAgentContextPaginatorBase = AioPaginator[TraverseAgentContextResponseTypeDef]
else:
    _TraverseAgentContextPaginatorBase = AioPaginator  # type: ignore[assignment]


class TraverseAgentContextPaginator(_TraverseAgentContextPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/paginator/TraverseAgentContext.html#Context.Paginator.TraverseAgentContext)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/paginators/#traverseagentcontextpaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[TraverseAgentContextRequestPaginateTypeDef]
    ) -> AioPageIterator[TraverseAgentContextResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/paginator/TraverseAgentContext.html#Context.Paginator.TraverseAgentContext.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/paginators/#traverseagentcontextpaginator)
        """
