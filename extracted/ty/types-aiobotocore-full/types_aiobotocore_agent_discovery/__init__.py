"""
Main interface for agent-discovery service.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_agent_discovery/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session
    from types_aiobotocore_agent_discovery import (
        AgentDiscoveryClient,
        Client,
        SearchPublicRecordsPaginator,
    )

    session = get_session()
    async with session.create_client("agent-discovery") as client:
        client: AgentDiscoveryClient
        ...


    search_public_records_paginator: SearchPublicRecordsPaginator = client.get_paginator("search_public_records")
    ```
"""

from .client import AgentDiscoveryClient
from .paginator import SearchPublicRecordsPaginator

Client = AgentDiscoveryClient


__all__ = ("AgentDiscoveryClient", "Client", "SearchPublicRecordsPaginator")
