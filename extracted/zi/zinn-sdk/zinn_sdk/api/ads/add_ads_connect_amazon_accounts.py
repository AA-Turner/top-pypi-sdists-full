from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.add_ads_connect_amazon_accounts_body import AddAdsConnectAmazonAccountsBody
from ...models.add_ads_connect_amazon_accounts_response_201 import AddAdsConnectAmazonAccountsResponse201
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    grant_id: UUID,
    *,
    body: AddAdsConnectAmazonAccountsBody,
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
        "url": "/v1/ads/connect/amazon/grants/{grant_id}".format(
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
) -> AddAdsConnectAmazonAccountsResponse201 | Error | None:
    if response.status_code == 201:
        response_201 = AddAdsConnectAmazonAccountsResponse201.from_dict(response.json())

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
) -> Response[AddAdsConnectAmazonAccountsResponse201 | Error]:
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
    body: AddAdsConnectAmazonAccountsBody,
    org_id: UUID | Unset = UNSET,
) -> Response[AddAdsConnectAmazonAccountsResponse201 | Error]:
    """Connect the picked Amazon Ads profiles — one connection each — and read them.

     Gated on `ads.manage`; audit action `ads.connection_create`. Up to 100 profiles a call;
    `customer_ids` are `<region>-<profileId>` (`na`, `eu` or `fe`). Each new connection's first
    campaigns-and-spend read starts on its own (Temporal). Amazon builds reports asynchronously: the
    workflow requests a v3 Sponsored Products report and polls it with durable timers (up to 6 h) — no
    worker waits on it; read back with `getAdsNetworkCampaigns`.

    Args:
        grant_id (UUID):
        org_id (UUID | Unset):
        body (AddAdsConnectAmazonAccountsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AddAdsConnectAmazonAccountsResponse201 | Error]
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
    body: AddAdsConnectAmazonAccountsBody,
    org_id: UUID | Unset = UNSET,
) -> AddAdsConnectAmazonAccountsResponse201 | Error | None:
    """Connect the picked Amazon Ads profiles — one connection each — and read them.

     Gated on `ads.manage`; audit action `ads.connection_create`. Up to 100 profiles a call;
    `customer_ids` are `<region>-<profileId>` (`na`, `eu` or `fe`). Each new connection's first
    campaigns-and-spend read starts on its own (Temporal). Amazon builds reports asynchronously: the
    workflow requests a v3 Sponsored Products report and polls it with durable timers (up to 6 h) — no
    worker waits on it; read back with `getAdsNetworkCampaigns`.

    Args:
        grant_id (UUID):
        org_id (UUID | Unset):
        body (AddAdsConnectAmazonAccountsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AddAdsConnectAmazonAccountsResponse201 | Error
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
    body: AddAdsConnectAmazonAccountsBody,
    org_id: UUID | Unset = UNSET,
) -> Response[AddAdsConnectAmazonAccountsResponse201 | Error]:
    """Connect the picked Amazon Ads profiles — one connection each — and read them.

     Gated on `ads.manage`; audit action `ads.connection_create`. Up to 100 profiles a call;
    `customer_ids` are `<region>-<profileId>` (`na`, `eu` or `fe`). Each new connection's first
    campaigns-and-spend read starts on its own (Temporal). Amazon builds reports asynchronously: the
    workflow requests a v3 Sponsored Products report and polls it with durable timers (up to 6 h) — no
    worker waits on it; read back with `getAdsNetworkCampaigns`.

    Args:
        grant_id (UUID):
        org_id (UUID | Unset):
        body (AddAdsConnectAmazonAccountsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AddAdsConnectAmazonAccountsResponse201 | Error]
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
    body: AddAdsConnectAmazonAccountsBody,
    org_id: UUID | Unset = UNSET,
) -> AddAdsConnectAmazonAccountsResponse201 | Error | None:
    """Connect the picked Amazon Ads profiles — one connection each — and read them.

     Gated on `ads.manage`; audit action `ads.connection_create`. Up to 100 profiles a call;
    `customer_ids` are `<region>-<profileId>` (`na`, `eu` or `fe`). Each new connection's first
    campaigns-and-spend read starts on its own (Temporal). Amazon builds reports asynchronously: the
    workflow requests a v3 Sponsored Products report and polls it with durable timers (up to 6 h) — no
    worker waits on it; read back with `getAdsNetworkCampaigns`.

    Args:
        grant_id (UUID):
        org_id (UUID | Unset):
        body (AddAdsConnectAmazonAccountsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AddAdsConnectAmazonAccountsResponse201 | Error
    """

    return (
        await asyncio_detailed(
            grant_id=grant_id,
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
