from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.connect_refusal import ConnectRefusal
from ...models.create_connected_server_body import CreateConnectedServerBody
from ...models.create_connected_server_response_201 import CreateConnectedServerResponse201
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: CreateConnectedServerBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/compute/connected-servers",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ConnectRefusal | CreateConnectedServerResponse201 | Error | None:
    if response.status_code == 201:
        response_201 = CreateConnectedServerResponse201.from_dict(response.json())

        return response_201

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())

        return response_400

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 422:
        response_422 = ConnectRefusal.from_dict(response.json())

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
) -> Response[ConnectRefusal | CreateConnectedServerResponse201 | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: CreateConnectedServerBody,
) -> Response[ConnectRefusal | CreateConnectedServerResponse201 | Error]:
    """Start connecting a server; returns the ONE install line (single use, 30 minutes).

     Creates the machine in `awaiting_install` and returns `install_line` (a `curl … | sudo sh` line
    carrying a single-use token valid for 30 minutes; never shown again). Refused `422 {error.code}`
    with `unsupported_os`, `mode_not_offered`, or `not_in_good_standing` (a server that would not be
    free needs the account in good standing). Needs `billing.payment.manage`. Audited
    `compute.connected_server.create`.

    Args:
        body (CreateConnectedServerBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ConnectRefusal | CreateConnectedServerResponse201 | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: CreateConnectedServerBody,
) -> ConnectRefusal | CreateConnectedServerResponse201 | Error | None:
    """Start connecting a server; returns the ONE install line (single use, 30 minutes).

     Creates the machine in `awaiting_install` and returns `install_line` (a `curl … | sudo sh` line
    carrying a single-use token valid for 30 minutes; never shown again). Refused `422 {error.code}`
    with `unsupported_os`, `mode_not_offered`, or `not_in_good_standing` (a server that would not be
    free needs the account in good standing). Needs `billing.payment.manage`. Audited
    `compute.connected_server.create`.

    Args:
        body (CreateConnectedServerBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ConnectRefusal | CreateConnectedServerResponse201 | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: CreateConnectedServerBody,
) -> Response[ConnectRefusal | CreateConnectedServerResponse201 | Error]:
    """Start connecting a server; returns the ONE install line (single use, 30 minutes).

     Creates the machine in `awaiting_install` and returns `install_line` (a `curl … | sudo sh` line
    carrying a single-use token valid for 30 minutes; never shown again). Refused `422 {error.code}`
    with `unsupported_os`, `mode_not_offered`, or `not_in_good_standing` (a server that would not be
    free needs the account in good standing). Needs `billing.payment.manage`. Audited
    `compute.connected_server.create`.

    Args:
        body (CreateConnectedServerBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ConnectRefusal | CreateConnectedServerResponse201 | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: CreateConnectedServerBody,
) -> ConnectRefusal | CreateConnectedServerResponse201 | Error | None:
    """Start connecting a server; returns the ONE install line (single use, 30 minutes).

     Creates the machine in `awaiting_install` and returns `install_line` (a `curl … | sudo sh` line
    carrying a single-use token valid for 30 minutes; never shown again). Refused `422 {error.code}`
    with `unsupported_os`, `mode_not_offered`, or `not_in_good_standing` (a server that would not be
    free needs the account in good standing). Needs `billing.payment.manage`. Audited
    `compute.connected_server.create`.

    Args:
        body (CreateConnectedServerBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ConnectRefusal | CreateConnectedServerResponse201 | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
