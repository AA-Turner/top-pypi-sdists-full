from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.add_ads_connect_x_accounts_body import AddAdsConnectXAccountsBody
from ...models.add_ads_connect_x_accounts_response_201 import AddAdsConnectXAccountsResponse201
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    grant_id: UUID,
    *,
    body: AddAdsConnectXAccountsBody,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/connect/x/grants/{grant_id}".format(
            grant_id=quote(str(grant_id), safe=""),
        ),
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AddAdsConnectXAccountsResponse201 | Error | None:
    if response.status_code == 201:
        response_201 = AddAdsConnectXAccountsResponse201.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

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
) -> Response[AddAdsConnectXAccountsResponse201 | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    grant_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AddAdsConnectXAccountsBody,
    org_id: UUID | Unset = UNSET,
) -> Response[AddAdsConnectXAccountsResponse201 | Error]:
    """Connect the picked X ad accounts — one connection each.

     Gated on `ads.manage`; audit action `ads.connection_create`. Every action class starts `approve`. Up
    to 100 accounts a call; `customer_ids` are X ad account ids (lower-case base-36, a sandbox one as
    `sbx-<id>`). A change approved for a LIVE X account is refused with `xWritesOff` until live X writes
    are switched on (Vault `secret/platform/x-ads` `production_writes`); a sandbox account is written
    normally.

    Args:
        grant_id (UUID):
        org_id (UUID | Unset):
        body (AddAdsConnectXAccountsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AddAdsConnectXAccountsResponse201 | Error]
    """

    kwargs = _get_kwargs(
        grant_id=grant_id,
        body=body,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    grant_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AddAdsConnectXAccountsBody,
    org_id: UUID | Unset = UNSET,
) -> AddAdsConnectXAccountsResponse201 | Error | None:
    """Connect the picked X ad accounts — one connection each.

     Gated on `ads.manage`; audit action `ads.connection_create`. Every action class starts `approve`. Up
    to 100 accounts a call; `customer_ids` are X ad account ids (lower-case base-36, a sandbox one as
    `sbx-<id>`). A change approved for a LIVE X account is refused with `xWritesOff` until live X writes
    are switched on (Vault `secret/platform/x-ads` `production_writes`); a sandbox account is written
    normally.

    Args:
        grant_id (UUID):
        org_id (UUID | Unset):
        body (AddAdsConnectXAccountsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AddAdsConnectXAccountsResponse201 | Error
    """

    return sync_detailed(
        grant_id=grant_id,
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    grant_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AddAdsConnectXAccountsBody,
    org_id: UUID | Unset = UNSET,
) -> Response[AddAdsConnectXAccountsResponse201 | Error]:
    """Connect the picked X ad accounts — one connection each.

     Gated on `ads.manage`; audit action `ads.connection_create`. Every action class starts `approve`. Up
    to 100 accounts a call; `customer_ids` are X ad account ids (lower-case base-36, a sandbox one as
    `sbx-<id>`). A change approved for a LIVE X account is refused with `xWritesOff` until live X writes
    are switched on (Vault `secret/platform/x-ads` `production_writes`); a sandbox account is written
    normally.

    Args:
        grant_id (UUID):
        org_id (UUID | Unset):
        body (AddAdsConnectXAccountsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AddAdsConnectXAccountsResponse201 | Error]
    """

    kwargs = _get_kwargs(
        grant_id=grant_id,
        body=body,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    grant_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AddAdsConnectXAccountsBody,
    org_id: UUID | Unset = UNSET,
) -> AddAdsConnectXAccountsResponse201 | Error | None:
    """Connect the picked X ad accounts — one connection each.

     Gated on `ads.manage`; audit action `ads.connection_create`. Every action class starts `approve`. Up
    to 100 accounts a call; `customer_ids` are X ad account ids (lower-case base-36, a sandbox one as
    `sbx-<id>`). A change approved for a LIVE X account is refused with `xWritesOff` until live X writes
    are switched on (Vault `secret/platform/x-ads` `production_writes`); a sandbox account is written
    normally.

    Args:
        grant_id (UUID):
        org_id (UUID | Unset):
        body (AddAdsConnectXAccountsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AddAdsConnectXAccountsResponse201 | Error
    """

    return (
        await asyncio_detailed(
            grant_id=grant_id,
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
