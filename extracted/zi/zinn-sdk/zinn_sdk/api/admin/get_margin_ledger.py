import datetime
from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.margin_ledger import MarginLedger
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    from_: datetime.date,
    to: datetime.date,
    currency: str | Unset = "USD",
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_from_ = from_.isoformat()
    params["from"] = json_from_

    json_to = to.isoformat()
    params["to"] = json_to

    params["currency"] = currency

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/accounting/margin",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | MarginLedger | None:
    if response.status_code == 200:
        response_200 = MarginLedger.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | MarginLedger]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    from_: datetime.date,
    to: datetime.date,
    currency: str | Unset = "USD",
) -> Response[Error | MarginLedger]:
    """Revenue less Zinn®'s own cost, per plan (staff).

     The platform margin ledger (#709). Revenue is read from **issued invoices** — the same source the
    VAT return uses, so the two screens cannot disagree about what a period sold — and costed against
    `PlanVersion.cost_minor`.

    ⛔⛔ **Zinn®'s cost base. Staff only, audit-logged, and it appears in no customer-facing payload
    anywhere on the platform** (§2.4 — the same engine-secret family as `TldPrice.cost_minor` and
    `OrderLine.registrar_cost_minor`). A reseller's own margin is a **different endpoint** with a
    different payload (`/v1/reseller/margin`), not this one with a scope flag: that separation is the
    control, because a flag is one boolean away from disclosing our wholesale to a customer.

    ⛔ **An unknown cost is `null`, never `0`.** A zero cost is a claim that the plan is free to serve,
    and reported as margin it would show 100% on every plan nobody has costed — the report would look
    healthiest exactly where it knows least. `coverage_bps` says what share of the period's revenue
    actually has a cost behind it.

    Args:
        from_ (datetime.date):
        to (datetime.date):
        currency (str | Unset):  Default: 'USD'.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarginLedger]
    """

    kwargs = _get_kwargs(
        from_=from_,
        to=to,
        currency=currency,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    from_: datetime.date,
    to: datetime.date,
    currency: str | Unset = "USD",
) -> Error | MarginLedger | None:
    """Revenue less Zinn®'s own cost, per plan (staff).

     The platform margin ledger (#709). Revenue is read from **issued invoices** — the same source the
    VAT return uses, so the two screens cannot disagree about what a period sold — and costed against
    `PlanVersion.cost_minor`.

    ⛔⛔ **Zinn®'s cost base. Staff only, audit-logged, and it appears in no customer-facing payload
    anywhere on the platform** (§2.4 — the same engine-secret family as `TldPrice.cost_minor` and
    `OrderLine.registrar_cost_minor`). A reseller's own margin is a **different endpoint** with a
    different payload (`/v1/reseller/margin`), not this one with a scope flag: that separation is the
    control, because a flag is one boolean away from disclosing our wholesale to a customer.

    ⛔ **An unknown cost is `null`, never `0`.** A zero cost is a claim that the plan is free to serve,
    and reported as margin it would show 100% on every plan nobody has costed — the report would look
    healthiest exactly where it knows least. `coverage_bps` says what share of the period's revenue
    actually has a cost behind it.

    Args:
        from_ (datetime.date):
        to (datetime.date):
        currency (str | Unset):  Default: 'USD'.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarginLedger
    """

    return sync_detailed(
        client=client,
        from_=from_,
        to=to,
        currency=currency,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    from_: datetime.date,
    to: datetime.date,
    currency: str | Unset = "USD",
) -> Response[Error | MarginLedger]:
    """Revenue less Zinn®'s own cost, per plan (staff).

     The platform margin ledger (#709). Revenue is read from **issued invoices** — the same source the
    VAT return uses, so the two screens cannot disagree about what a period sold — and costed against
    `PlanVersion.cost_minor`.

    ⛔⛔ **Zinn®'s cost base. Staff only, audit-logged, and it appears in no customer-facing payload
    anywhere on the platform** (§2.4 — the same engine-secret family as `TldPrice.cost_minor` and
    `OrderLine.registrar_cost_minor`). A reseller's own margin is a **different endpoint** with a
    different payload (`/v1/reseller/margin`), not this one with a scope flag: that separation is the
    control, because a flag is one boolean away from disclosing our wholesale to a customer.

    ⛔ **An unknown cost is `null`, never `0`.** A zero cost is a claim that the plan is free to serve,
    and reported as margin it would show 100% on every plan nobody has costed — the report would look
    healthiest exactly where it knows least. `coverage_bps` says what share of the period's revenue
    actually has a cost behind it.

    Args:
        from_ (datetime.date):
        to (datetime.date):
        currency (str | Unset):  Default: 'USD'.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarginLedger]
    """

    kwargs = _get_kwargs(
        from_=from_,
        to=to,
        currency=currency,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    from_: datetime.date,
    to: datetime.date,
    currency: str | Unset = "USD",
) -> Error | MarginLedger | None:
    """Revenue less Zinn®'s own cost, per plan (staff).

     The platform margin ledger (#709). Revenue is read from **issued invoices** — the same source the
    VAT return uses, so the two screens cannot disagree about what a period sold — and costed against
    `PlanVersion.cost_minor`.

    ⛔⛔ **Zinn®'s cost base. Staff only, audit-logged, and it appears in no customer-facing payload
    anywhere on the platform** (§2.4 — the same engine-secret family as `TldPrice.cost_minor` and
    `OrderLine.registrar_cost_minor`). A reseller's own margin is a **different endpoint** with a
    different payload (`/v1/reseller/margin`), not this one with a scope flag: that separation is the
    control, because a flag is one boolean away from disclosing our wholesale to a customer.

    ⛔ **An unknown cost is `null`, never `0`.** A zero cost is a claim that the plan is free to serve,
    and reported as margin it would show 100% on every plan nobody has costed — the report would look
    healthiest exactly where it knows least. `coverage_bps` says what share of the period's revenue
    actually has a cost behind it.

    Args:
        from_ (datetime.date):
        to (datetime.date):
        currency (str | Unset):  Default: 'USD'.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarginLedger
    """

    return (
        await asyncio_detailed(
            client=client,
            from_=from_,
            to=to,
            currency=currency,
        )
    ).parsed
