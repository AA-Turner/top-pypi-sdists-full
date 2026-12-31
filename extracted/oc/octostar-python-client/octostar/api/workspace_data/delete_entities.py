"""Delete entities endpoint - permanently removed.

The route ``DELETE /api/v1/entities/delete`` no longer exists. The functions
below preserve their import paths and signatures for compatibility but raise
:class:`DeprecatedEndpointError` on call. The error names the v2 routes.
"""

from typing import List, Optional, Union

from ...client import Client
from ...errors import DeprecatedEndpointError
from ...models.acknowledgement import Acknowledgement
from ...models.delete_entities_response_401 import DeleteEntitiesResponse401
from ...models.delete_entities_response_409 import DeleteEntitiesResponse409
from ...models.delete_entities_response_500 import DeleteEntitiesResponse500
from ...types import Response, Unset

_ENDPOINT = "delete_entities"
REMOVED_MSG = """DELETE /api/v1/entities/delete was removed. Call the v2 routes instead:
DELETE /api/v2/entities/{os_workspace}/_records for records, with body {"ids": [...]} (up to 10,000, one workspace
per call; without it the route deletes every record of the workspace; one id that is not a live record fails the
whole call), POST /api/v2/files/delete for files and folders,
DELETE /api/v2/workspaces/{os_workspace} for a workspace. They answer 202 and run a job (files/delete: one per
workspace, in jobs[]); poll GET /api/v1/tasks/status/{tracking_id} if you need the delete to be done.
DELETE /api/v2/entities/{os_workspace}/{entity_uid} deletes one entity, also a permission row, before it answers."""

_Parsed = Union[
    Acknowledgement,
    DeleteEntitiesResponse401,
    DeleteEntitiesResponse409,
    DeleteEntitiesResponse500,
]


def sync_detailed(
    *,
    client: Client = None,
    json_body: Optional[List[str]] = None,
    recurse: Union[Unset, None, bool] = False,
    accept: Union[Unset, str] = "application/json",
) -> Response[_Parsed]:
    raise DeprecatedEndpointError(_ENDPOINT, REMOVED_MSG)


def sync(
    *,
    client: Client = None,
    json_body: Optional[List[str]] = None,
    recurse: Union[Unset, None, bool] = False,
    accept: Union[Unset, str] = "application/json",
) -> Optional[_Parsed]:
    raise DeprecatedEndpointError(_ENDPOINT, REMOVED_MSG)


async def asyncio_detailed(
    *,
    client: Client = None,
    json_body: Optional[List[str]] = None,
    recurse: Union[Unset, None, bool] = False,
    accept: Union[Unset, str] = "application/json",
) -> Response[_Parsed]:
    raise DeprecatedEndpointError(_ENDPOINT, REMOVED_MSG)


async def asyncio(
    *,
    client: Client = None,
    json_body: Optional[List[str]] = None,
    recurse: Union[Unset, None, bool] = False,
    accept: Union[Unset, str] = "application/json",
) -> Optional[_Parsed]:
    raise DeprecatedEndpointError(_ENDPOINT, REMOVED_MSG)
