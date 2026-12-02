from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_ads_word_press_sites_response_200 import ListAdsWordPressSitesResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params["limit"] = limit

    params["cursor"] = cursor

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/wordpress/sites",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListAdsWordPressSitesResponse200 | None:
    if response.status_code == 200:
        response_200 = ListAdsWordPressSitesResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ListAdsWordPressSitesResponse200]:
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
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
) -> Response[Error | ListAdsWordPressSitesResponse200]:
    """The organisation's WordPress sites connected with the Zinn® Ads plugin.

     Gated on `ads.view` (docs/1006 §102). Connected sites and pairing codes that have not expired yet.
    Each site says whether Cloudflare fronts it (`cloudflare_detected`, measured by the plugin), its tag
    mode (`browser` or `zaraz`), whether to offer Zaraz mode, and in Zaraz mode the purchases sent
    through Zaraz against what the ad networks credited over the latest tracking-check window
    (`zaraz_health`). Cursor-paged newest first: follow `page.next_cursor` while `page.has_more` is true
    (there is no cap on the total).

    Args:
        org_id (UUID | Unset):
        limit (int | Unset):  Default: 50.
        cursor (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAdsWordPressSitesResponse200]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        limit=limit,
        cursor=cursor,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
) -> Error | ListAdsWordPressSitesResponse200 | None:
    """The organisation's WordPress sites connected with the Zinn® Ads plugin.

     Gated on `ads.view` (docs/1006 §102). Connected sites and pairing codes that have not expired yet.
    Each site says whether Cloudflare fronts it (`cloudflare_detected`, measured by the plugin), its tag
    mode (`browser` or `zaraz`), whether to offer Zaraz mode, and in Zaraz mode the purchases sent
    through Zaraz against what the ad networks credited over the latest tracking-check window
    (`zaraz_health`). Cursor-paged newest first: follow `page.next_cursor` while `page.has_more` is true
    (there is no cap on the total).

    Args:
        org_id (UUID | Unset):
        limit (int | Unset):  Default: 50.
        cursor (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAdsWordPressSitesResponse200
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
        limit=limit,
        cursor=cursor,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
) -> Response[Error | ListAdsWordPressSitesResponse200]:
    """The organisation's WordPress sites connected with the Zinn® Ads plugin.

     Gated on `ads.view` (docs/1006 §102). Connected sites and pairing codes that have not expired yet.
    Each site says whether Cloudflare fronts it (`cloudflare_detected`, measured by the plugin), its tag
    mode (`browser` or `zaraz`), whether to offer Zaraz mode, and in Zaraz mode the purchases sent
    through Zaraz against what the ad networks credited over the latest tracking-check window
    (`zaraz_health`). Cursor-paged newest first: follow `page.next_cursor` while `page.has_more` is true
    (there is no cap on the total).

    Args:
        org_id (UUID | Unset):
        limit (int | Unset):  Default: 50.
        cursor (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAdsWordPressSitesResponse200]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        limit=limit,
        cursor=cursor,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
) -> Error | ListAdsWordPressSitesResponse200 | None:
    """The organisation's WordPress sites connected with the Zinn® Ads plugin.

     Gated on `ads.view` (docs/1006 §102). Connected sites and pairing codes that have not expired yet.
    Each site says whether Cloudflare fronts it (`cloudflare_detected`, measured by the plugin), its tag
    mode (`browser` or `zaraz`), whether to offer Zaraz mode, and in Zaraz mode the purchases sent
    through Zaraz against what the ad networks credited over the latest tracking-check window
    (`zaraz_health`). Cursor-paged newest first: follow `page.next_cursor` while `page.has_more` is true
    (there is no cap on the total).

    Args:
        org_id (UUID | Unset):
        limit (int | Unset):  Default: 50.
        cursor (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAdsWordPressSitesResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
            limit=limit,
            cursor=cursor,
        )
    ).parsed
