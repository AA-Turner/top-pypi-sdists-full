from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_halt_own_plugin_version_body import AdminHaltOwnPluginVersionBody
from ...models.error import Error
from ...models.own_plugin_version_halt import OwnPluginVersionHalt
from ...types import Response


def _get_kwargs(
    *,
    body: AdminHaltOwnPluginVersionBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/plugin-updates/halts",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | OwnPluginVersionHalt | None:
    if response.status_code == 200:
        response_200 = OwnPluginVersionHalt.from_dict(response.json())

        return response_200

    if response.status_code == 201:
        response_201 = OwnPluginVersionHalt.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | OwnPluginVersionHalt]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AdminHaltOwnPluginVersionBody,
) -> Response[Error | OwnPluginVersionHalt]:
    """Stop one version of one of our plugins everywhere (staff).

     The staff counterpart of the automatic halt: the version is offered to no site — no customer ring,
    and not on the partner release manifest — until the halt is released. Re-arms a halt staff had
    released. `201` when this changed anything, `200` when the version was already halted. Audited.
    Requires staff `wpplugins.publish`.

    Args:
        body (AdminHaltOwnPluginVersionBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | OwnPluginVersionHalt]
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
    body: AdminHaltOwnPluginVersionBody,
) -> Error | OwnPluginVersionHalt | None:
    """Stop one version of one of our plugins everywhere (staff).

     The staff counterpart of the automatic halt: the version is offered to no site — no customer ring,
    and not on the partner release manifest — until the halt is released. Re-arms a halt staff had
    released. `201` when this changed anything, `200` when the version was already halted. Audited.
    Requires staff `wpplugins.publish`.

    Args:
        body (AdminHaltOwnPluginVersionBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | OwnPluginVersionHalt
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AdminHaltOwnPluginVersionBody,
) -> Response[Error | OwnPluginVersionHalt]:
    """Stop one version of one of our plugins everywhere (staff).

     The staff counterpart of the automatic halt: the version is offered to no site — no customer ring,
    and not on the partner release manifest — until the halt is released. Re-arms a halt staff had
    released. `201` when this changed anything, `200` when the version was already halted. Audited.
    Requires staff `wpplugins.publish`.

    Args:
        body (AdminHaltOwnPluginVersionBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | OwnPluginVersionHalt]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: AdminHaltOwnPluginVersionBody,
) -> Error | OwnPluginVersionHalt | None:
    """Stop one version of one of our plugins everywhere (staff).

     The staff counterpart of the automatic halt: the version is offered to no site — no customer ring,
    and not on the partner release manifest — until the halt is released. Re-arms a halt staff had
    released. `201` when this changed anything, `200` when the version was already halted. Audited.
    Requires staff `wpplugins.publish`.

    Args:
        body (AdminHaltOwnPluginVersionBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | OwnPluginVersionHalt
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
