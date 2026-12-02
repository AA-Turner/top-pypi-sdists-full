from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.add_ads_connect_chat_gpt_accounts_body import AddAdsConnectChatGptAccountsBody
from ...models.add_ads_connect_chat_gpt_accounts_response_201 import AddAdsConnectChatGptAccountsResponse201
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    grant_id: UUID,
    *,
    body: AddAdsConnectChatGptAccountsBody,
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
        "url": "/v1/ads/connect/chatgpt/grants/{grant_id}".format(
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
) -> AddAdsConnectChatGptAccountsResponse201 | Error | None:
    if response.status_code == 201:
        response_201 = AddAdsConnectChatGptAccountsResponse201.from_dict(response.json())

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
) -> Response[AddAdsConnectChatGptAccountsResponse201 | Error]:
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
    body: AddAdsConnectChatGptAccountsBody,
    org_id: UUID | Unset = UNSET,
) -> Response[AddAdsConnectChatGptAccountsResponse201 | Error]:
    """Connect the key's ChatGPT Ads account and start reading its figures.

     Gated on `ads.manage`; audit action `ads.connection_create`. `customer_ids` is the account id the
    picker listed (`adacct_…`, lower case). The new connection's day figures (spend, clicks, impressions
    and conversions per ad group and day, money as integer micros of the account currency) start reading
    on their own (Temporal), READ ONLY, then the history backfill.

    Args:
        grant_id (UUID):
        org_id (UUID | Unset):
        body (AddAdsConnectChatGptAccountsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AddAdsConnectChatGptAccountsResponse201 | Error]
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
    body: AddAdsConnectChatGptAccountsBody,
    org_id: UUID | Unset = UNSET,
) -> AddAdsConnectChatGptAccountsResponse201 | Error | None:
    """Connect the key's ChatGPT Ads account and start reading its figures.

     Gated on `ads.manage`; audit action `ads.connection_create`. `customer_ids` is the account id the
    picker listed (`adacct_…`, lower case). The new connection's day figures (spend, clicks, impressions
    and conversions per ad group and day, money as integer micros of the account currency) start reading
    on their own (Temporal), READ ONLY, then the history backfill.

    Args:
        grant_id (UUID):
        org_id (UUID | Unset):
        body (AddAdsConnectChatGptAccountsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AddAdsConnectChatGptAccountsResponse201 | Error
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
    body: AddAdsConnectChatGptAccountsBody,
    org_id: UUID | Unset = UNSET,
) -> Response[AddAdsConnectChatGptAccountsResponse201 | Error]:
    """Connect the key's ChatGPT Ads account and start reading its figures.

     Gated on `ads.manage`; audit action `ads.connection_create`. `customer_ids` is the account id the
    picker listed (`adacct_…`, lower case). The new connection's day figures (spend, clicks, impressions
    and conversions per ad group and day, money as integer micros of the account currency) start reading
    on their own (Temporal), READ ONLY, then the history backfill.

    Args:
        grant_id (UUID):
        org_id (UUID | Unset):
        body (AddAdsConnectChatGptAccountsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AddAdsConnectChatGptAccountsResponse201 | Error]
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
    body: AddAdsConnectChatGptAccountsBody,
    org_id: UUID | Unset = UNSET,
) -> AddAdsConnectChatGptAccountsResponse201 | Error | None:
    """Connect the key's ChatGPT Ads account and start reading its figures.

     Gated on `ads.manage`; audit action `ads.connection_create`. `customer_ids` is the account id the
    picker listed (`adacct_…`, lower case). The new connection's day figures (spend, clicks, impressions
    and conversions per ad group and day, money as integer micros of the account currency) start reading
    on their own (Temporal), READ ONLY, then the history backfill.

    Args:
        grant_id (UUID):
        org_id (UUID | Unset):
        body (AddAdsConnectChatGptAccountsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AddAdsConnectChatGptAccountsResponse201 | Error
    """

    return (
        await asyncio_detailed(
            grant_id=grant_id,
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
