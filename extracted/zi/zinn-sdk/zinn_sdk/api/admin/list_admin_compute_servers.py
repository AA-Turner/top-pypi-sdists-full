from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_compute_server_list import AdminComputeServerList
from ...models.error import Error
from ...models.list_admin_compute_servers_comp import ListAdminComputeServersComp
from ...models.list_admin_compute_servers_management import ListAdminComputeServersManagement
from ...models.list_admin_compute_servers_management_mode import ListAdminComputeServersManagementMode
from ...models.list_admin_compute_servers_origin import ListAdminComputeServersOrigin
from ...models.list_admin_compute_servers_suspended import ListAdminComputeServersSuspended
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
    include_retired: bool | Unset = False,
    suspended: ListAdminComputeServersSuspended | Unset = ListAdminComputeServersSuspended.ALL,
    management_mode: ListAdminComputeServersManagementMode | Unset = UNSET,
    comp: ListAdminComputeServersComp | Unset = UNSET,
    management: ListAdminComputeServersManagement | Unset = UNSET,
    origin: ListAdminComputeServersOrigin | Unset = UNSET,
    deploy_target: str | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params["include_retired"] = include_retired

    json_suspended: str | Unset = UNSET
    if not isinstance(suspended, Unset):
        json_suspended = suspended.value

    params["suspended"] = json_suspended

    json_management_mode: str | Unset = UNSET
    if not isinstance(management_mode, Unset):
        json_management_mode = management_mode.value

    params["management_mode"] = json_management_mode

    json_comp: str | Unset = UNSET
    if not isinstance(comp, Unset):
        json_comp = comp.value

    params["comp"] = json_comp

    json_management: str | Unset = UNSET
    if not isinstance(management, Unset):
        json_management = management.value

    params["management"] = json_management

    json_origin: str | Unset = UNSET
    if not isinstance(origin, Unset):
        json_origin = origin.value

    params["origin"] = json_origin

    params["deploy_target"] = deploy_target

    params["cursor"] = cursor

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/compute/servers",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminComputeServerList | Error | None:
    if response.status_code == 200:
        response_200 = AdminComputeServerList.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AdminComputeServerList | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    include_retired: bool | Unset = False,
    suspended: ListAdminComputeServersSuspended | Unset = ListAdminComputeServersSuspended.ALL,
    management_mode: ListAdminComputeServersManagementMode | Unset = UNSET,
    comp: ListAdminComputeServersComp | Unset = UNSET,
    management: ListAdminComputeServersManagement | Unset = UNSET,
    origin: ListAdminComputeServersOrigin | Unset = UNSET,
    deploy_target: str | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[AdminComputeServerList | Error]:
    """The enrolled machines — the only staff read that returns a server id.

     ⛔⛔ **This read is what makes suspension performable at all.** `suspendComputeServer` and
    `unsuspendComputeServer` are keyed on a `ComputeServer` id, and until this endpoint existed **no
    staff-facing read returned one** (D14370). `discoverComputeServers` is not a substitute: it answers
    with the *vendor's* id for machines we have **not** enrolled, which is the opposite population and a
    different identifier. An operator held our id only in the instant they adopted a machine.

    ⛔ It is not the fleet list either. `GET /v1/admin/fleet/servers` returns **worker hosts** — a
    different table — so the same parameter name there names a different thing, and a screen built from
    it would render and then 404 on every action.

    ⭐ The journey this completes, and why `org_id` is the filter that matters: an abuse complaint
    arrives, `listAbuseReports` gives the `org_id`, and this gives that org's machines and their ids.
    Suspend then has something to be given.

    ⛔ **No addresses**, the same rule the suspension payload follows. Tying a complaint to an address is
    a detail read against one machine, audited — never a cross-tenant list of every customer IP we host.

    Requires the staff key `abuse.view` **or** `customer.view`: a role that only watches the abuse queue
    must still be able to find the machine it is about to act on.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        include_retired (bool | Unset):  Default: False.
        suspended (ListAdminComputeServersSuspended | Unset):  Default:
            ListAdminComputeServersSuspended.ALL.
        management_mode (ListAdminComputeServersManagementMode | Unset):
        comp (ListAdminComputeServersComp | Unset):
        management (ListAdminComputeServersManagement | Unset):
        origin (ListAdminComputeServersOrigin | Unset):
        deploy_target (str | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminComputeServerList | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        include_retired=include_retired,
        suspended=suspended,
        management_mode=management_mode,
        comp=comp,
        management=management,
        origin=origin,
        deploy_target=deploy_target,
        cursor=cursor,
        limit=limit,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    include_retired: bool | Unset = False,
    suspended: ListAdminComputeServersSuspended | Unset = ListAdminComputeServersSuspended.ALL,
    management_mode: ListAdminComputeServersManagementMode | Unset = UNSET,
    comp: ListAdminComputeServersComp | Unset = UNSET,
    management: ListAdminComputeServersManagement | Unset = UNSET,
    origin: ListAdminComputeServersOrigin | Unset = UNSET,
    deploy_target: str | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> AdminComputeServerList | Error | None:
    """The enrolled machines — the only staff read that returns a server id.

     ⛔⛔ **This read is what makes suspension performable at all.** `suspendComputeServer` and
    `unsuspendComputeServer` are keyed on a `ComputeServer` id, and until this endpoint existed **no
    staff-facing read returned one** (D14370). `discoverComputeServers` is not a substitute: it answers
    with the *vendor's* id for machines we have **not** enrolled, which is the opposite population and a
    different identifier. An operator held our id only in the instant they adopted a machine.

    ⛔ It is not the fleet list either. `GET /v1/admin/fleet/servers` returns **worker hosts** — a
    different table — so the same parameter name there names a different thing, and a screen built from
    it would render and then 404 on every action.

    ⭐ The journey this completes, and why `org_id` is the filter that matters: an abuse complaint
    arrives, `listAbuseReports` gives the `org_id`, and this gives that org's machines and their ids.
    Suspend then has something to be given.

    ⛔ **No addresses**, the same rule the suspension payload follows. Tying a complaint to an address is
    a detail read against one machine, audited — never a cross-tenant list of every customer IP we host.

    Requires the staff key `abuse.view` **or** `customer.view`: a role that only watches the abuse queue
    must still be able to find the machine it is about to act on.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        include_retired (bool | Unset):  Default: False.
        suspended (ListAdminComputeServersSuspended | Unset):  Default:
            ListAdminComputeServersSuspended.ALL.
        management_mode (ListAdminComputeServersManagementMode | Unset):
        comp (ListAdminComputeServersComp | Unset):
        management (ListAdminComputeServersManagement | Unset):
        origin (ListAdminComputeServersOrigin | Unset):
        deploy_target (str | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminComputeServerList | Error
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
        include_retired=include_retired,
        suspended=suspended,
        management_mode=management_mode,
        comp=comp,
        management=management,
        origin=origin,
        deploy_target=deploy_target,
        cursor=cursor,
        limit=limit,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    include_retired: bool | Unset = False,
    suspended: ListAdminComputeServersSuspended | Unset = ListAdminComputeServersSuspended.ALL,
    management_mode: ListAdminComputeServersManagementMode | Unset = UNSET,
    comp: ListAdminComputeServersComp | Unset = UNSET,
    management: ListAdminComputeServersManagement | Unset = UNSET,
    origin: ListAdminComputeServersOrigin | Unset = UNSET,
    deploy_target: str | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[AdminComputeServerList | Error]:
    """The enrolled machines — the only staff read that returns a server id.

     ⛔⛔ **This read is what makes suspension performable at all.** `suspendComputeServer` and
    `unsuspendComputeServer` are keyed on a `ComputeServer` id, and until this endpoint existed **no
    staff-facing read returned one** (D14370). `discoverComputeServers` is not a substitute: it answers
    with the *vendor's* id for machines we have **not** enrolled, which is the opposite population and a
    different identifier. An operator held our id only in the instant they adopted a machine.

    ⛔ It is not the fleet list either. `GET /v1/admin/fleet/servers` returns **worker hosts** — a
    different table — so the same parameter name there names a different thing, and a screen built from
    it would render and then 404 on every action.

    ⭐ The journey this completes, and why `org_id` is the filter that matters: an abuse complaint
    arrives, `listAbuseReports` gives the `org_id`, and this gives that org's machines and their ids.
    Suspend then has something to be given.

    ⛔ **No addresses**, the same rule the suspension payload follows. Tying a complaint to an address is
    a detail read against one machine, audited — never a cross-tenant list of every customer IP we host.

    Requires the staff key `abuse.view` **or** `customer.view`: a role that only watches the abuse queue
    must still be able to find the machine it is about to act on.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        include_retired (bool | Unset):  Default: False.
        suspended (ListAdminComputeServersSuspended | Unset):  Default:
            ListAdminComputeServersSuspended.ALL.
        management_mode (ListAdminComputeServersManagementMode | Unset):
        comp (ListAdminComputeServersComp | Unset):
        management (ListAdminComputeServersManagement | Unset):
        origin (ListAdminComputeServersOrigin | Unset):
        deploy_target (str | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminComputeServerList | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        include_retired=include_retired,
        suspended=suspended,
        management_mode=management_mode,
        comp=comp,
        management=management,
        origin=origin,
        deploy_target=deploy_target,
        cursor=cursor,
        limit=limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    include_retired: bool | Unset = False,
    suspended: ListAdminComputeServersSuspended | Unset = ListAdminComputeServersSuspended.ALL,
    management_mode: ListAdminComputeServersManagementMode | Unset = UNSET,
    comp: ListAdminComputeServersComp | Unset = UNSET,
    management: ListAdminComputeServersManagement | Unset = UNSET,
    origin: ListAdminComputeServersOrigin | Unset = UNSET,
    deploy_target: str | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> AdminComputeServerList | Error | None:
    """The enrolled machines — the only staff read that returns a server id.

     ⛔⛔ **This read is what makes suspension performable at all.** `suspendComputeServer` and
    `unsuspendComputeServer` are keyed on a `ComputeServer` id, and until this endpoint existed **no
    staff-facing read returned one** (D14370). `discoverComputeServers` is not a substitute: it answers
    with the *vendor's* id for machines we have **not** enrolled, which is the opposite population and a
    different identifier. An operator held our id only in the instant they adopted a machine.

    ⛔ It is not the fleet list either. `GET /v1/admin/fleet/servers` returns **worker hosts** — a
    different table — so the same parameter name there names a different thing, and a screen built from
    it would render and then 404 on every action.

    ⭐ The journey this completes, and why `org_id` is the filter that matters: an abuse complaint
    arrives, `listAbuseReports` gives the `org_id`, and this gives that org's machines and their ids.
    Suspend then has something to be given.

    ⛔ **No addresses**, the same rule the suspension payload follows. Tying a complaint to an address is
    a detail read against one machine, audited — never a cross-tenant list of every customer IP we host.

    Requires the staff key `abuse.view` **or** `customer.view`: a role that only watches the abuse queue
    must still be able to find the machine it is about to act on.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        include_retired (bool | Unset):  Default: False.
        suspended (ListAdminComputeServersSuspended | Unset):  Default:
            ListAdminComputeServersSuspended.ALL.
        management_mode (ListAdminComputeServersManagementMode | Unset):
        comp (ListAdminComputeServersComp | Unset):
        management (ListAdminComputeServersManagement | Unset):
        origin (ListAdminComputeServersOrigin | Unset):
        deploy_target (str | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminComputeServerList | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
            include_retired=include_retired,
            suspended=suspended,
            management_mode=management_mode,
            comp=comp,
            management=management,
            origin=origin,
            deploy_target=deploy_target,
            cursor=cursor,
            limit=limit,
        )
    ).parsed
