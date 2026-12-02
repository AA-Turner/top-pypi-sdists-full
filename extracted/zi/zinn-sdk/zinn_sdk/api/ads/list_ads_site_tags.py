from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_site_tag_list import AdsSiteTagList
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
        "method": "get",
        "url": "/v1/ads/site-tags",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AdsSiteTagList | Error | None:
    if response.status_code == 200:
        response_200 = AdsSiteTagList.from_dict(response.json())

        return response_200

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
) -> Response[AdsSiteTagList | Error]:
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
) -> Response[AdsSiteTagList | Error]:
    """Install on any site — the organisation's site tags with their install code.

     Gated on `ads.view` (docs/1006 §84, za-128). One row per non-WordPress site: the network tag ids
    (Google Ads `AW-…`, GA4 `G-…`, Microsoft UET, Meta pixel), the Google Ads conversion label per
    outcome kind and the consent default. `install` holds the universal snippet, the Shopify custom-
    pixel code and the GTM container path, all generated from the same row. `suggested_hosts` are sites
    already named as an ad account's tracking site that have no tag yet.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsSiteTagList | Error]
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
) -> AdsSiteTagList | Error | None:
    """Install on any site — the organisation's site tags with their install code.

     Gated on `ads.view` (docs/1006 §84, za-128). One row per non-WordPress site: the network tag ids
    (Google Ads `AW-…`, GA4 `G-…`, Microsoft UET, Meta pixel), the Google Ads conversion label per
    outcome kind and the consent default. `install` holds the universal snippet, the Shopify custom-
    pixel code and the GTM container path, all generated from the same row. `suggested_hosts` are sites
    already named as an ad account's tracking site that have no tag yet.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsSiteTagList | Error
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[AdsSiteTagList | Error]:
    """Install on any site — the organisation's site tags with their install code.

     Gated on `ads.view` (docs/1006 §84, za-128). One row per non-WordPress site: the network tag ids
    (Google Ads `AW-…`, GA4 `G-…`, Microsoft UET, Meta pixel), the Google Ads conversion label per
    outcome kind and the consent default. `install` holds the universal snippet, the Shopify custom-
    pixel code and the GTM container path, all generated from the same row. `suggested_hosts` are sites
    already named as an ad account's tracking site that have no tag yet.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsSiteTagList | Error]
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
) -> AdsSiteTagList | Error | None:
    """Install on any site — the organisation's site tags with their install code.

     Gated on `ads.view` (docs/1006 §84, za-128). One row per non-WordPress site: the network tag ids
    (Google Ads `AW-…`, GA4 `G-…`, Microsoft UET, Meta pixel), the Google Ads conversion label per
    outcome kind and the consent default. `install` holds the universal snippet, the Shopify custom-
    pixel code and the GTM container path, all generated from the same row. `suggested_hosts` are sites
    already named as an ad account's tracking site that have no tag yet.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsSiteTagList | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
        )
    ).parsed
