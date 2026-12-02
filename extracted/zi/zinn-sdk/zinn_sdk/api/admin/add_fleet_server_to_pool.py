from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.fleet_host_provision import FleetHostProvision
from ...types import Response


def _get_kwargs(
    pool: str,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/fleet/scale-out/{pool}/add-server".format(
            pool=quote(str(pool), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | FleetHostProvision | None:
    if response.status_code == 202:
        response_202 = FleetHostProvision.from_dict(response.json())

        return response_202

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | FleetHostProvision]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    pool: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | FleetHostProvision]:
    """Add a server to this pool — one click, no form (staff, audit-logged).

     Adds a server to the pool using the spec on its scale-out policy: the size, region, driver, web
    server and the next free `<prefix>-<n>` hostname. **There is no request body, and that is the
    point** — `POST /v1/admin/fleet/workers` takes five fields, and `Worker.serves_pool` matches
    exactly, so a mistyped pool builds a machine that costs money every month and can never receive a
    customer.

    The button and the automatic sweep therefore build **identical** boxes; if they did not, one of them
    would be building the wrong thing and only the rare path would show it. The request is **not**
    marked `automatic` — a human pressed it, and the alert that reports unattended spending must not
    fire for that.

    The licence-seat gate still refuses before any spend. Requires staff + `fleet.manage`.

    Args:
        pool (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | FleetHostProvision]
    """

    kwargs = _get_kwargs(
        pool=pool,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    pool: str,
    *,
    client: AuthenticatedClient | Client,
) -> Error | FleetHostProvision | None:
    """Add a server to this pool — one click, no form (staff, audit-logged).

     Adds a server to the pool using the spec on its scale-out policy: the size, region, driver, web
    server and the next free `<prefix>-<n>` hostname. **There is no request body, and that is the
    point** — `POST /v1/admin/fleet/workers` takes five fields, and `Worker.serves_pool` matches
    exactly, so a mistyped pool builds a machine that costs money every month and can never receive a
    customer.

    The button and the automatic sweep therefore build **identical** boxes; if they did not, one of them
    would be building the wrong thing and only the rare path would show it. The request is **not**
    marked `automatic` — a human pressed it, and the alert that reports unattended spending must not
    fire for that.

    The licence-seat gate still refuses before any spend. Requires staff + `fleet.manage`.

    Args:
        pool (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | FleetHostProvision
    """

    return sync_detailed(
        pool=pool,
        client=client,
    ).parsed


async def asyncio_detailed(
    pool: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | FleetHostProvision]:
    """Add a server to this pool — one click, no form (staff, audit-logged).

     Adds a server to the pool using the spec on its scale-out policy: the size, region, driver, web
    server and the next free `<prefix>-<n>` hostname. **There is no request body, and that is the
    point** — `POST /v1/admin/fleet/workers` takes five fields, and `Worker.serves_pool` matches
    exactly, so a mistyped pool builds a machine that costs money every month and can never receive a
    customer.

    The button and the automatic sweep therefore build **identical** boxes; if they did not, one of them
    would be building the wrong thing and only the rare path would show it. The request is **not**
    marked `automatic` — a human pressed it, and the alert that reports unattended spending must not
    fire for that.

    The licence-seat gate still refuses before any spend. Requires staff + `fleet.manage`.

    Args:
        pool (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | FleetHostProvision]
    """

    kwargs = _get_kwargs(
        pool=pool,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    pool: str,
    *,
    client: AuthenticatedClient | Client,
) -> Error | FleetHostProvision | None:
    """Add a server to this pool — one click, no form (staff, audit-logged).

     Adds a server to the pool using the spec on its scale-out policy: the size, region, driver, web
    server and the next free `<prefix>-<n>` hostname. **There is no request body, and that is the
    point** — `POST /v1/admin/fleet/workers` takes five fields, and `Worker.serves_pool` matches
    exactly, so a mistyped pool builds a machine that costs money every month and can never receive a
    customer.

    The button and the automatic sweep therefore build **identical** boxes; if they did not, one of them
    would be building the wrong thing and only the rare path would show it. The request is **not**
    marked `automatic` — a human pressed it, and the alert that reports unattended spending must not
    fire for that.

    The licence-seat gate still refuses before any spend. Requires staff + `fleet.manage`.

    Args:
        pool (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | FleetHostProvision
    """

    return (
        await asyncio_detailed(
            pool=pool,
            client=client,
        )
    ).parsed
