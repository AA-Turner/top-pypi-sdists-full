from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_connected_servers_response_200 import ListConnectedServersResponse200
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
        "method": "get",
        "url": "/v1/compute/connected-servers",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListConnectedServersResponse200 | None:
    if response.status_code == 200:
        response_200 = ListConnectedServersResponse200.from_dict(response.json())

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
) -> Response[Error | ListConnectedServersResponse200]:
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
) -> Response[Error | ListConnectedServersResponse200]:
    """The org's connected servers (connect your own server) and the next one's price.

     PANEL-L2 (docs/1270). A server the customer runs elsewhere and links with one install line. The
    first connected server is free; each further one is billed monthly (`next.amount_minor`, integer
    minor units). `offered_os` and `offered_modes` are what the wizard may offer (only what is built).
    `panel_consent_version` is the consent text version `POST …/panel` accepts today, so the dashboard
    never hardcodes it. Needs `sites.view`.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListConnectedServersResponse200]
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
) -> Error | ListConnectedServersResponse200 | None:
    """The org's connected servers (connect your own server) and the next one's price.

     PANEL-L2 (docs/1270). A server the customer runs elsewhere and links with one install line. The
    first connected server is free; each further one is billed monthly (`next.amount_minor`, integer
    minor units). `offered_os` and `offered_modes` are what the wizard may offer (only what is built).
    `panel_consent_version` is the consent text version `POST …/panel` accepts today, so the dashboard
    never hardcodes it. Needs `sites.view`.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListConnectedServersResponse200
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | ListConnectedServersResponse200]:
    """The org's connected servers (connect your own server) and the next one's price.

     PANEL-L2 (docs/1270). A server the customer runs elsewhere and links with one install line. The
    first connected server is free; each further one is billed monthly (`next.amount_minor`, integer
    minor units). `offered_os` and `offered_modes` are what the wizard may offer (only what is built).
    `panel_consent_version` is the consent text version `POST …/panel` accepts today, so the dashboard
    never hardcodes it. Needs `sites.view`.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListConnectedServersResponse200]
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
) -> Error | ListConnectedServersResponse200 | None:
    """The org's connected servers (connect your own server) and the next one's price.

     PANEL-L2 (docs/1270). A server the customer runs elsewhere and links with one install line. The
    first connected server is free; each further one is billed monthly (`next.amount_minor`, integer
    minor units). `offered_os` and `offered_modes` are what the wizard may offer (only what is built).
    `panel_consent_version` is the consent text version `POST …/panel` accepts today, so the dashboard
    never hardcodes it. Needs `sites.view`.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListConnectedServersResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
        )
    ).parsed
