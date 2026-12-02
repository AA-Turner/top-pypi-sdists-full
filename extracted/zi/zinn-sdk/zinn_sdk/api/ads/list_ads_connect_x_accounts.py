from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_ads_connect_x_accounts_response_200 import ListAdsConnectXAccountsResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    grant_id: UUID,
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
        "url": "/v1/ads/connect/x/grants/{grant_id}".format(
            grant_id=quote(str(grant_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListAdsConnectXAccountsResponse200 | None:
    if response.status_code == 200:
        response_200 = ListAdsConnectXAccountsResponse200.from_dict(response.json())

        return response_200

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
) -> Response[Error | ListAdsConnectXAccountsResponse200]:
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
    org_id: UUID | Unset = UNSET,
) -> Response[Error | ListAdsConnectXAccountsResponse200]:
    """The X ad accounts one X sign-in reaches — live and sandbox.

     Gated on `ads.manage`. Every ad account the signed-in X user can reach on X's live Ads API, then
    every SANDBOX account (`sandbox: true`, id `sbx-<id>`): a sandbox account runs no ads and spends
    nothing, for trying Zinn® Ads safely. `connected` marks accounts the organisation already has.

    Args:
        grant_id (UUID):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAdsConnectXAccountsResponse200]
    """

    kwargs = _get_kwargs(
        grant_id=grant_id,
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
    org_id: UUID | Unset = UNSET,
) -> Error | ListAdsConnectXAccountsResponse200 | None:
    """The X ad accounts one X sign-in reaches — live and sandbox.

     Gated on `ads.manage`. Every ad account the signed-in X user can reach on X's live Ads API, then
    every SANDBOX account (`sandbox: true`, id `sbx-<id>`): a sandbox account runs no ads and spends
    nothing, for trying Zinn® Ads safely. `connected` marks accounts the organisation already has.

    Args:
        grant_id (UUID):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAdsConnectXAccountsResponse200
    """

    return sync_detailed(
        grant_id=grant_id,
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    grant_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | ListAdsConnectXAccountsResponse200]:
    """The X ad accounts one X sign-in reaches — live and sandbox.

     Gated on `ads.manage`. Every ad account the signed-in X user can reach on X's live Ads API, then
    every SANDBOX account (`sandbox: true`, id `sbx-<id>`): a sandbox account runs no ads and spends
    nothing, for trying Zinn® Ads safely. `connected` marks accounts the organisation already has.

    Args:
        grant_id (UUID):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAdsConnectXAccountsResponse200]
    """

    kwargs = _get_kwargs(
        grant_id=grant_id,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    grant_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Error | ListAdsConnectXAccountsResponse200 | None:
    """The X ad accounts one X sign-in reaches — live and sandbox.

     Gated on `ads.manage`. Every ad account the signed-in X user can reach on X's live Ads API, then
    every SANDBOX account (`sandbox: true`, id `sbx-<id>`): a sandbox account runs no ads and spends
    nothing, for trying Zinn® Ads safely. `connected` marks accounts the organisation already has.

    Args:
        grant_id (UUID):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAdsConnectXAccountsResponse200
    """

    return (
        await asyncio_detailed(
            grant_id=grant_id,
            client=client,
            org_id=org_id,
        )
    ).parsed
