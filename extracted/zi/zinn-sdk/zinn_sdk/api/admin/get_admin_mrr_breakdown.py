from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_mrr_breakdown import AdminMrrBreakdown
from ...models.error import Error
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/mrr/breakdown",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminMrrBreakdown | Error | None:
    if response.status_code == 200:
        response_200 = AdminMrrBreakdown.from_dict(response.json())

        return response_200

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AdminMrrBreakdown | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdminMrrBreakdown | Error]:
    """THE MRR split into hosting and tools, each with its lines, items and trials; domains in their own
    section.

     Owner ruling 2026-11-26 (DAY-0882). A partition of `GET /v1/admin/mrr`, built from the same rows
    (`engine/billing/mrr_breakdown.py`): `usd_minor`/`gbp_minor` are that endpoint's totals and the
    families add up to them to the cent (largest-remainder rounding). Family = the product line's
    `revenue_category` (catalogue data) for a subscription, `tools` for an add-on charge (lined by the
    add-on's catalogue category), `other` for any other recurring charge. Each family has `lines`, each
    line `items` (a plan, an add-on). Domain renewals are LEFT OUT of `usd_minor` (owner 2026-11-26) and
    reported in `domains`: their count, MRR and annual run rate, per TLD. Every row carries `arr_*` = 12
    x its monthly figure. `trials` are active trials on real organisations in good standing, with the
    monthly USD list price they would pay; they are NEVER inside `usd_minor`. Money is integer minor
    units, net of tax. Staff only. Cached for every staff caller (`engine/billing/mrr_cache.py`):
    computed at most once a minute, a stale body served while one request recomputes; `as_of` is when it
    was computed.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminMrrBreakdown | Error]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> AdminMrrBreakdown | Error | None:
    """THE MRR split into hosting and tools, each with its lines, items and trials; domains in their own
    section.

     Owner ruling 2026-11-26 (DAY-0882). A partition of `GET /v1/admin/mrr`, built from the same rows
    (`engine/billing/mrr_breakdown.py`): `usd_minor`/`gbp_minor` are that endpoint's totals and the
    families add up to them to the cent (largest-remainder rounding). Family = the product line's
    `revenue_category` (catalogue data) for a subscription, `tools` for an add-on charge (lined by the
    add-on's catalogue category), `other` for any other recurring charge. Each family has `lines`, each
    line `items` (a plan, an add-on). Domain renewals are LEFT OUT of `usd_minor` (owner 2026-11-26) and
    reported in `domains`: their count, MRR and annual run rate, per TLD. Every row carries `arr_*` = 12
    x its monthly figure. `trials` are active trials on real organisations in good standing, with the
    monthly USD list price they would pay; they are NEVER inside `usd_minor`. Money is integer minor
    units, net of tax. Staff only. Cached for every staff caller (`engine/billing/mrr_cache.py`):
    computed at most once a minute, a stale body served while one request recomputes; `as_of` is when it
    was computed.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminMrrBreakdown | Error
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdminMrrBreakdown | Error]:
    """THE MRR split into hosting and tools, each with its lines, items and trials; domains in their own
    section.

     Owner ruling 2026-11-26 (DAY-0882). A partition of `GET /v1/admin/mrr`, built from the same rows
    (`engine/billing/mrr_breakdown.py`): `usd_minor`/`gbp_minor` are that endpoint's totals and the
    families add up to them to the cent (largest-remainder rounding). Family = the product line's
    `revenue_category` (catalogue data) for a subscription, `tools` for an add-on charge (lined by the
    add-on's catalogue category), `other` for any other recurring charge. Each family has `lines`, each
    line `items` (a plan, an add-on). Domain renewals are LEFT OUT of `usd_minor` (owner 2026-11-26) and
    reported in `domains`: their count, MRR and annual run rate, per TLD. Every row carries `arr_*` = 12
    x its monthly figure. `trials` are active trials on real organisations in good standing, with the
    monthly USD list price they would pay; they are NEVER inside `usd_minor`. Money is integer minor
    units, net of tax. Staff only. Cached for every staff caller (`engine/billing/mrr_cache.py`):
    computed at most once a minute, a stale body served while one request recomputes; `as_of` is when it
    was computed.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminMrrBreakdown | Error]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> AdminMrrBreakdown | Error | None:
    """THE MRR split into hosting and tools, each with its lines, items and trials; domains in their own
    section.

     Owner ruling 2026-11-26 (DAY-0882). A partition of `GET /v1/admin/mrr`, built from the same rows
    (`engine/billing/mrr_breakdown.py`): `usd_minor`/`gbp_minor` are that endpoint's totals and the
    families add up to them to the cent (largest-remainder rounding). Family = the product line's
    `revenue_category` (catalogue data) for a subscription, `tools` for an add-on charge (lined by the
    add-on's catalogue category), `other` for any other recurring charge. Each family has `lines`, each
    line `items` (a plan, an add-on). Domain renewals are LEFT OUT of `usd_minor` (owner 2026-11-26) and
    reported in `domains`: their count, MRR and annual run rate, per TLD. Every row carries `arr_*` = 12
    x its monthly figure. `trials` are active trials on real organisations in good standing, with the
    monthly USD list price they would pay; they are NEVER inside `usd_minor`. Money is integer minor
    units, net of tax. Staff only. Cached for every staff caller (`engine/billing/mrr_cache.py`):
    computed at most once a minute, a stale body served while one request recomputes; `as_of` is when it
    was computed.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminMrrBreakdown | Error
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
