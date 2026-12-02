from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_acquisition_quality import AdsAcquisitionQuality
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    connection_id: UUID,
    *,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["cursor"] = cursor

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/connections/{connection_id}/acquisition-quality".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdsAcquisitionQuality | Error | None:
    if response.status_code == 200:
        response_200 = AdsAcquisitionQuality.from_dict(response.json())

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
) -> Response[AdsAcquisitionQuality | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[AdsAcquisitionQuality | Error]:
    """Customer quality per keyword, ad group and country — bad-customer rate against the rest of the
    account (za-215).

     Gated on `ads.view`. Refreshed by the connection's daily audit (docs/1006 §45) — never a network
    call in the request. Every paid customer is traced to the keyword, ad group and country that
    acquired them; a customer is BAD when (per `basis`) they were refunded, charged back, cancelled
    within `rule.early_cancel_days` days, or opened many support tickets. A customer's account reads
    only its own checkout connectors' sales (za-119): a connector reports refunds only, so its `basis`
    is `[refund]` and it has no country rows. Rates are integer basis points; `baseline_bp` on a row is
    the REST of the account (the term left out). `verdict`: `finding` (an open one-click suggestion to
    pause the keyword or ad group, or exclude the country; Apply is `POST …/findings/{id}/apply`, with
    Undo), `owner_locked`, `held_sample` (fewer than `rule.min_bad` bad customers), `held_baseline` (the
    rest of the account has fewer than `rule.min_baseline_paid` paid customers), `held_rate` (below
    `rule.rate_factor` times the rest). No buyer is ever named. Paged, never capped: `total` is every
    term in the report; follow `page.next_cursor` until `page.has_more` is false to read them all, in
    the report's order. A cursor is tied to one day's report — after the next audit re-writes it, an old
    cursor is a `422`, never a page of a different list.

    Args:
        connection_id (UUID):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsAcquisitionQuality | Error]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        cursor=cursor,
        limit=limit,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> AdsAcquisitionQuality | Error | None:
    """Customer quality per keyword, ad group and country — bad-customer rate against the rest of the
    account (za-215).

     Gated on `ads.view`. Refreshed by the connection's daily audit (docs/1006 §45) — never a network
    call in the request. Every paid customer is traced to the keyword, ad group and country that
    acquired them; a customer is BAD when (per `basis`) they were refunded, charged back, cancelled
    within `rule.early_cancel_days` days, or opened many support tickets. A customer's account reads
    only its own checkout connectors' sales (za-119): a connector reports refunds only, so its `basis`
    is `[refund]` and it has no country rows. Rates are integer basis points; `baseline_bp` on a row is
    the REST of the account (the term left out). `verdict`: `finding` (an open one-click suggestion to
    pause the keyword or ad group, or exclude the country; Apply is `POST …/findings/{id}/apply`, with
    Undo), `owner_locked`, `held_sample` (fewer than `rule.min_bad` bad customers), `held_baseline` (the
    rest of the account has fewer than `rule.min_baseline_paid` paid customers), `held_rate` (below
    `rule.rate_factor` times the rest). No buyer is ever named. Paged, never capped: `total` is every
    term in the report; follow `page.next_cursor` until `page.has_more` is false to read them all, in
    the report's order. A cursor is tied to one day's report — after the next audit re-writes it, an old
    cursor is a `422`, never a page of a different list.

    Args:
        connection_id (UUID):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsAcquisitionQuality | Error
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
        cursor=cursor,
        limit=limit,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[AdsAcquisitionQuality | Error]:
    """Customer quality per keyword, ad group and country — bad-customer rate against the rest of the
    account (za-215).

     Gated on `ads.view`. Refreshed by the connection's daily audit (docs/1006 §45) — never a network
    call in the request. Every paid customer is traced to the keyword, ad group and country that
    acquired them; a customer is BAD when (per `basis`) they were refunded, charged back, cancelled
    within `rule.early_cancel_days` days, or opened many support tickets. A customer's account reads
    only its own checkout connectors' sales (za-119): a connector reports refunds only, so its `basis`
    is `[refund]` and it has no country rows. Rates are integer basis points; `baseline_bp` on a row is
    the REST of the account (the term left out). `verdict`: `finding` (an open one-click suggestion to
    pause the keyword or ad group, or exclude the country; Apply is `POST …/findings/{id}/apply`, with
    Undo), `owner_locked`, `held_sample` (fewer than `rule.min_bad` bad customers), `held_baseline` (the
    rest of the account has fewer than `rule.min_baseline_paid` paid customers), `held_rate` (below
    `rule.rate_factor` times the rest). No buyer is ever named. Paged, never capped: `total` is every
    term in the report; follow `page.next_cursor` until `page.has_more` is false to read them all, in
    the report's order. A cursor is tied to one day's report — after the next audit re-writes it, an old
    cursor is a `422`, never a page of a different list.

    Args:
        connection_id (UUID):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsAcquisitionQuality | Error]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        cursor=cursor,
        limit=limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> AdsAcquisitionQuality | Error | None:
    """Customer quality per keyword, ad group and country — bad-customer rate against the rest of the
    account (za-215).

     Gated on `ads.view`. Refreshed by the connection's daily audit (docs/1006 §45) — never a network
    call in the request. Every paid customer is traced to the keyword, ad group and country that
    acquired them; a customer is BAD when (per `basis`) they were refunded, charged back, cancelled
    within `rule.early_cancel_days` days, or opened many support tickets. A customer's account reads
    only its own checkout connectors' sales (za-119): a connector reports refunds only, so its `basis`
    is `[refund]` and it has no country rows. Rates are integer basis points; `baseline_bp` on a row is
    the REST of the account (the term left out). `verdict`: `finding` (an open one-click suggestion to
    pause the keyword or ad group, or exclude the country; Apply is `POST …/findings/{id}/apply`, with
    Undo), `owner_locked`, `held_sample` (fewer than `rule.min_bad` bad customers), `held_baseline` (the
    rest of the account has fewer than `rule.min_baseline_paid` paid customers), `held_rate` (below
    `rule.rate_factor` times the rest). No buyer is ever named. Paged, never capped: `total` is every
    term in the report; follow `page.next_cursor` until `page.has_more` is false to read them all, in
    the report's order. A cursor is tied to one day's report — after the next audit re-writes it, an old
    cursor is a `422`, never a page of a different list.

    Args:
        connection_id (UUID):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsAcquisitionQuality | Error
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
            cursor=cursor,
            limit=limit,
        )
    ).parsed
