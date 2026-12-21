from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.bulk_cdn_rebalance import BulkCdnRebalance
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
        "url": "/v1/bulk-jobs/cdn-rebalance",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> BulkCdnRebalance | Error | None:
    if response.status_code == 200:
        response_200 = BulkCdnRebalance.from_dict(response.json())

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
) -> Response[BulkCdnRebalance | Error]:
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
) -> Response[BulkCdnRebalance | Error]:
    """Re-balance my network - a previewed plan to spread sites across the pool CDNs.

     Reads where the selected org's footprint-free sites sit on the pool CDN networks and proposes moves:
    every site after the first on a pool account shared by more than one of the org's sites
    (`shared_account`), then the excess on any network carrying more than its fair share, `ceil(sites /
    networks offered)` (`heavy_network`), each to the least-used network the site's plan INCLUDES. A
    move that would not make the spread better is never proposed.

    **It writes nothing and starts nothing.** The dashboard shows the plan, the customer confirms, and
    the moves run as ordinary `cdn_move` bulk jobs (`POST /v1/bulk-jobs`, `params.to_kind=platform`,
    `params.to_vendor` = the job's network), one per entry in `jobs`, so every move passes the CDN tab's
    own guards. Sites on the customer's own CDN account, passthrough sites, sites whose edge belongs to
    their host and sites with no edge yet are never planned; they are counted in `skipped` by reason,
    never dropped.

    Requires `sites.view` and `hosting.cdn.manage` in ONE org (`org_id`, or the `X-Zinn-Org` header); a
    job belongs to exactly one org, so the plan does too.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BulkCdnRebalance | Error]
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
) -> BulkCdnRebalance | Error | None:
    """Re-balance my network - a previewed plan to spread sites across the pool CDNs.

     Reads where the selected org's footprint-free sites sit on the pool CDN networks and proposes moves:
    every site after the first on a pool account shared by more than one of the org's sites
    (`shared_account`), then the excess on any network carrying more than its fair share, `ceil(sites /
    networks offered)` (`heavy_network`), each to the least-used network the site's plan INCLUDES. A
    move that would not make the spread better is never proposed.

    **It writes nothing and starts nothing.** The dashboard shows the plan, the customer confirms, and
    the moves run as ordinary `cdn_move` bulk jobs (`POST /v1/bulk-jobs`, `params.to_kind=platform`,
    `params.to_vendor` = the job's network), one per entry in `jobs`, so every move passes the CDN tab's
    own guards. Sites on the customer's own CDN account, passthrough sites, sites whose edge belongs to
    their host and sites with no edge yet are never planned; they are counted in `skipped` by reason,
    never dropped.

    Requires `sites.view` and `hosting.cdn.manage` in ONE org (`org_id`, or the `X-Zinn-Org` header); a
    job belongs to exactly one org, so the plan does too.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BulkCdnRebalance | Error
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[BulkCdnRebalance | Error]:
    """Re-balance my network - a previewed plan to spread sites across the pool CDNs.

     Reads where the selected org's footprint-free sites sit on the pool CDN networks and proposes moves:
    every site after the first on a pool account shared by more than one of the org's sites
    (`shared_account`), then the excess on any network carrying more than its fair share, `ceil(sites /
    networks offered)` (`heavy_network`), each to the least-used network the site's plan INCLUDES. A
    move that would not make the spread better is never proposed.

    **It writes nothing and starts nothing.** The dashboard shows the plan, the customer confirms, and
    the moves run as ordinary `cdn_move` bulk jobs (`POST /v1/bulk-jobs`, `params.to_kind=platform`,
    `params.to_vendor` = the job's network), one per entry in `jobs`, so every move passes the CDN tab's
    own guards. Sites on the customer's own CDN account, passthrough sites, sites whose edge belongs to
    their host and sites with no edge yet are never planned; they are counted in `skipped` by reason,
    never dropped.

    Requires `sites.view` and `hosting.cdn.manage` in ONE org (`org_id`, or the `X-Zinn-Org` header); a
    job belongs to exactly one org, so the plan does too.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BulkCdnRebalance | Error]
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
) -> BulkCdnRebalance | Error | None:
    """Re-balance my network - a previewed plan to spread sites across the pool CDNs.

     Reads where the selected org's footprint-free sites sit on the pool CDN networks and proposes moves:
    every site after the first on a pool account shared by more than one of the org's sites
    (`shared_account`), then the excess on any network carrying more than its fair share, `ceil(sites /
    networks offered)` (`heavy_network`), each to the least-used network the site's plan INCLUDES. A
    move that would not make the spread better is never proposed.

    **It writes nothing and starts nothing.** The dashboard shows the plan, the customer confirms, and
    the moves run as ordinary `cdn_move` bulk jobs (`POST /v1/bulk-jobs`, `params.to_kind=platform`,
    `params.to_vendor` = the job's network), one per entry in `jobs`, so every move passes the CDN tab's
    own guards. Sites on the customer's own CDN account, passthrough sites, sites whose edge belongs to
    their host and sites with no edge yet are never planned; they are counted in `skipped` by reason,
    never dropped.

    Requires `sites.view` and `hosting.cdn.manage` in ONE org (`org_id`, or the `X-Zinn-Org` header); a
    job belongs to exactly one org, so the plan does too.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BulkCdnRebalance | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
        )
    ).parsed
