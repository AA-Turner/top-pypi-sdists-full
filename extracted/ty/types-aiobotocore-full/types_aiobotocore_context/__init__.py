"""
Main interface for context service.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session
    from types_aiobotocore_context import (
        Client,
        ContextClient,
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
    async with session.create_client("context") as client:
        client: ContextClient
        ...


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

from .client import ContextClient
from .paginator import (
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

Client = ContextClient


__all__ = (
    "Client",
    "ContextClient",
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
