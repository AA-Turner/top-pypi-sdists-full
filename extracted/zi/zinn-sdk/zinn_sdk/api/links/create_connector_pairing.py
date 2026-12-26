from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.create_connector_pairing_response_201 import CreateConnectorPairingResponse201
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/content/external-sites/pairing",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> CreateConnectorPairingResponse201 | Error | None:
    if response.status_code == 201:
        response_201 = CreateConnectorPairingResponse201.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[CreateConnectorPairingResponse201 | Error]:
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
) -> Response[CreateConnectorPairingResponse201 | Error]:
    """A one-time code for the Zinn® connector plugin.

     Gated on `links.edit`. Install the Zinn® connector plugin on the WordPress site and paste this code
    into it; the plugin creates its own application password and connects the site, so nothing is copied
    by hand. The code is single-use and expires in thirty minutes. Asking again returns your own unused
    code while it has at least ten minutes left, and a new one after that.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CreateConnectorPairingResponse201 | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> CreateConnectorPairingResponse201 | Error | None:
    """A one-time code for the Zinn® connector plugin.

     Gated on `links.edit`. Install the Zinn® connector plugin on the WordPress site and paste this code
    into it; the plugin creates its own application password and connects the site, so nothing is copied
    by hand. The code is single-use and expires in thirty minutes. Asking again returns your own unused
    code while it has at least ten minutes left, and a new one after that.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CreateConnectorPairingResponse201 | Error
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[CreateConnectorPairingResponse201 | Error]:
    """A one-time code for the Zinn® connector plugin.

     Gated on `links.edit`. Install the Zinn® connector plugin on the WordPress site and paste this code
    into it; the plugin creates its own application password and connects the site, so nothing is copied
    by hand. The code is single-use and expires in thirty minutes. Asking again returns your own unused
    code while it has at least ten minutes left, and a new one after that.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CreateConnectorPairingResponse201 | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> CreateConnectorPairingResponse201 | Error | None:
    """A one-time code for the Zinn® connector plugin.

     Gated on `links.edit`. Install the Zinn® connector plugin on the WordPress site and paste this code
    into it; the plugin creates its own application password and connects the site, so nothing is copied
    by hand. The code is single-use and expires in thirty minutes. Asking again returns your own unused
    code while it has at least ten minutes left, and a new one after that.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CreateConnectorPairingResponse201 | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
        )
    ).parsed
