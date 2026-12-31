"""Removed: ``DELETE /api/v1/entities/delete`` no longer exists.

``sync`` and ``asyncio`` keep their signatures and raise
:class:`DeprecatedEndpointError`, which names the v2 routes.
"""

from typing import List

from ...api.workspace_data.delete_entities import REMOVED_MSG
from ...client import Client
from ...errors import DeprecatedEndpointError


def sync(
    os_relationship_uids: List[str],
    safe: bool = False,
    raise_on_missing: bool = False,
    client: Client = None,
):
    raise DeprecatedEndpointError("delete_relationships", REMOVED_MSG)


async def asyncio(
    os_relationship_uids: List[str],
    safe: bool = False,
    raise_on_missing: bool = False,
    client: Client = None,
):
    raise DeprecatedEndpointError("delete_relationships", REMOVED_MSG)
