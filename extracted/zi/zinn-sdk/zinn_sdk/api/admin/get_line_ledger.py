from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.line_ledger import LineLedger
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/line-ledger",
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | LineLedger | None:
    if response.status_code == 200:
        response_200 = LineLedger.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | LineLedger]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | LineLedger]:
    """Every product line — price, our cost, margin, live customers, deploy target.

     The commercial view of the catalogue (owner ask 2026-08-16). One row per product line, each carrying
    its plans with list prices per currency and term, what the plan costs **us**, the derived
    contribution margin, the number of customers on it right now, and the exact place a purchase deploys
    to (`20i`, `PBN Line`, `Main Fleet`, `20i Managed Cloud · AWS`, …).

    Every figure is measured from live rows; nothing is seeded or hardcoded. The active-customer count
    is a cross-tenant read on the privileged admin connection — `active_scope` names the instrument that
    produced it, because an org-scoped `0` is indistinguishable from a real one.

    `cost_minor` is **null when nobody has entered a cost**, and that is different from zero: null
    renders as unknown, zero is a claim that the plan is free to serve (true of the managed shared
    range, which is a flat-fee unlimited reseller account). `margin_pct` is null whenever the cost is
    unknown or the price is not positive, rather than being computed from an assumption. Requires staff
    + `plans.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | LineLedger]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | LineLedger | None:
    """Every product line — price, our cost, margin, live customers, deploy target.

     The commercial view of the catalogue (owner ask 2026-08-16). One row per product line, each carrying
    its plans with list prices per currency and term, what the plan costs **us**, the derived
    contribution margin, the number of customers on it right now, and the exact place a purchase deploys
    to (`20i`, `PBN Line`, `Main Fleet`, `20i Managed Cloud · AWS`, …).

    Every figure is measured from live rows; nothing is seeded or hardcoded. The active-customer count
    is a cross-tenant read on the privileged admin connection — `active_scope` names the instrument that
    produced it, because an org-scoped `0` is indistinguishable from a real one.

    `cost_minor` is **null when nobody has entered a cost**, and that is different from zero: null
    renders as unknown, zero is a claim that the plan is free to serve (true of the managed shared
    range, which is a flat-fee unlimited reseller account). `margin_pct` is null whenever the cost is
    unknown or the price is not positive, rather than being computed from an assumption. Requires staff
    + `plans.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | LineLedger
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | LineLedger]:
    """Every product line — price, our cost, margin, live customers, deploy target.

     The commercial view of the catalogue (owner ask 2026-08-16). One row per product line, each carrying
    its plans with list prices per currency and term, what the plan costs **us**, the derived
    contribution margin, the number of customers on it right now, and the exact place a purchase deploys
    to (`20i`, `PBN Line`, `Main Fleet`, `20i Managed Cloud · AWS`, …).

    Every figure is measured from live rows; nothing is seeded or hardcoded. The active-customer count
    is a cross-tenant read on the privileged admin connection — `active_scope` names the instrument that
    produced it, because an org-scoped `0` is indistinguishable from a real one.

    `cost_minor` is **null when nobody has entered a cost**, and that is different from zero: null
    renders as unknown, zero is a claim that the plan is free to serve (true of the managed shared
    range, which is a flat-fee unlimited reseller account). `margin_pct` is null whenever the cost is
    unknown or the price is not positive, rather than being computed from an assumption. Requires staff
    + `plans.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | LineLedger]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | LineLedger | None:
    """Every product line — price, our cost, margin, live customers, deploy target.

     The commercial view of the catalogue (owner ask 2026-08-16). One row per product line, each carrying
    its plans with list prices per currency and term, what the plan costs **us**, the derived
    contribution margin, the number of customers on it right now, and the exact place a purchase deploys
    to (`20i`, `PBN Line`, `Main Fleet`, `20i Managed Cloud · AWS`, …).

    Every figure is measured from live rows; nothing is seeded or hardcoded. The active-customer count
    is a cross-tenant read on the privileged admin connection — `active_scope` names the instrument that
    produced it, because an org-scoped `0` is indistinguishable from a real one.

    `cost_minor` is **null when nobody has entered a cost**, and that is different from zero: null
    renders as unknown, zero is a claim that the plan is free to serve (true of the managed shared
    range, which is a flat-fee unlimited reseller account). `margin_pct` is null whenever the cost is
    unknown or the price is not positive, rather than being computed from an assumption. Requires staff
    + `plans.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | LineLedger
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
