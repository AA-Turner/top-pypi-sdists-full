from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.reseller_service_package_choices import ResellerServicePackageChoices
from ...types import UNSET, Response, Unset


def _get_kwargs(
    site_id: UUID,
    *,
    org_id: UUID | Unset = UNSET,
    currency: str | Unset = UNSET,
    interval: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params["currency"] = currency

    params["interval"] = interval

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/reseller/services/{site_id}/package".format(
            site_id=quote(str(site_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ResellerServicePackageChoices | None:
    if response.status_code == 200:
        response_200 = ResellerServicePackageChoices.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ResellerServicePackageChoices]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    currency: str | Unset = UNSET,
    interval: str | Unset = UNSET,
) -> Response[Error | ResellerServicePackageChoices]:
    """Which packages this client's service could move onto, and what each costs you.

     The upgrade/downgrade picker your billing panel renders. Every plan this service could move to, each
    already scored against what the client is actually using, with the refusals applied — so a downgrade
    that would strand them over their own disk or database allowance is reported as ineligible here
    rather than failing when your customer presses the button. Requires `reseller.view`.

    Two prices per option, and they answer different questions. `wholesale_amount_minor` is what **Zinn®
    charges you** for a period of that plan, after your programme's discount. `sell_amount_minor` is
    what **you charge your client** — your own price-list row where you have authored one, otherwise our
    list price plus your default markup. Both are integer minor units with an ISO currency code, and
    both are `null` — never `0` — when the catalogue holds no price in the currency asked for: a zero is
    a number a billing panel will invoice.

    `blocked_reason` is a **stable code, never prose**: `usage_exceeds` · `account_over_limit` ·
    `platform_mismatch` · `no_price` · `unknown_package_type` · `different_target` · `no_package_type`.
    Your panel renders it in your own language. `blocked_detail` carries the numbers behind
    `usage_exceeds` so a screen can say which limit and by how much.

    `changeable: false` means the **surface** is shut whatever plan is chosen, and `reason` says which:
    `no_subscription`, `not_billable`, `no_package_type`, `subscription_not_live`, or `renewal_unpaid`
    (pay first: a renewal is unpaid, so a plan change is refused until it is paid).

    ⛔ `shared_subscription` is **retired** (2026-09-08) and this surface no longer returns it. It shut
    the screen whenever one subscription covered several of a client's sites — which is what a multi-
    site plan is — so a reseller's panel could not offer an upgrade to exactly the clients most likely
    to want one. A plan covering several sites is now moved for all of them together.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        currency (str | Unset):
        interval (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ResellerServicePackageChoices]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        org_id=org_id,
        currency=currency,
        interval=interval,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    currency: str | Unset = UNSET,
    interval: str | Unset = UNSET,
) -> Error | ResellerServicePackageChoices | None:
    """Which packages this client's service could move onto, and what each costs you.

     The upgrade/downgrade picker your billing panel renders. Every plan this service could move to, each
    already scored against what the client is actually using, with the refusals applied — so a downgrade
    that would strand them over their own disk or database allowance is reported as ineligible here
    rather than failing when your customer presses the button. Requires `reseller.view`.

    Two prices per option, and they answer different questions. `wholesale_amount_minor` is what **Zinn®
    charges you** for a period of that plan, after your programme's discount. `sell_amount_minor` is
    what **you charge your client** — your own price-list row where you have authored one, otherwise our
    list price plus your default markup. Both are integer minor units with an ISO currency code, and
    both are `null` — never `0` — when the catalogue holds no price in the currency asked for: a zero is
    a number a billing panel will invoice.

    `blocked_reason` is a **stable code, never prose**: `usage_exceeds` · `account_over_limit` ·
    `platform_mismatch` · `no_price` · `unknown_package_type` · `different_target` · `no_package_type`.
    Your panel renders it in your own language. `blocked_detail` carries the numbers behind
    `usage_exceeds` so a screen can say which limit and by how much.

    `changeable: false` means the **surface** is shut whatever plan is chosen, and `reason` says which:
    `no_subscription`, `not_billable`, `no_package_type`, `subscription_not_live`, or `renewal_unpaid`
    (pay first: a renewal is unpaid, so a plan change is refused until it is paid).

    ⛔ `shared_subscription` is **retired** (2026-09-08) and this surface no longer returns it. It shut
    the screen whenever one subscription covered several of a client's sites — which is what a multi-
    site plan is — so a reseller's panel could not offer an upgrade to exactly the clients most likely
    to want one. A plan covering several sites is now moved for all of them together.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        currency (str | Unset):
        interval (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ResellerServicePackageChoices
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
        org_id=org_id,
        currency=currency,
        interval=interval,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    currency: str | Unset = UNSET,
    interval: str | Unset = UNSET,
) -> Response[Error | ResellerServicePackageChoices]:
    """Which packages this client's service could move onto, and what each costs you.

     The upgrade/downgrade picker your billing panel renders. Every plan this service could move to, each
    already scored against what the client is actually using, with the refusals applied — so a downgrade
    that would strand them over their own disk or database allowance is reported as ineligible here
    rather than failing when your customer presses the button. Requires `reseller.view`.

    Two prices per option, and they answer different questions. `wholesale_amount_minor` is what **Zinn®
    charges you** for a period of that plan, after your programme's discount. `sell_amount_minor` is
    what **you charge your client** — your own price-list row where you have authored one, otherwise our
    list price plus your default markup. Both are integer minor units with an ISO currency code, and
    both are `null` — never `0` — when the catalogue holds no price in the currency asked for: a zero is
    a number a billing panel will invoice.

    `blocked_reason` is a **stable code, never prose**: `usage_exceeds` · `account_over_limit` ·
    `platform_mismatch` · `no_price` · `unknown_package_type` · `different_target` · `no_package_type`.
    Your panel renders it in your own language. `blocked_detail` carries the numbers behind
    `usage_exceeds` so a screen can say which limit and by how much.

    `changeable: false` means the **surface** is shut whatever plan is chosen, and `reason` says which:
    `no_subscription`, `not_billable`, `no_package_type`, `subscription_not_live`, or `renewal_unpaid`
    (pay first: a renewal is unpaid, so a plan change is refused until it is paid).

    ⛔ `shared_subscription` is **retired** (2026-09-08) and this surface no longer returns it. It shut
    the screen whenever one subscription covered several of a client's sites — which is what a multi-
    site plan is — so a reseller's panel could not offer an upgrade to exactly the clients most likely
    to want one. A plan covering several sites is now moved for all of them together.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        currency (str | Unset):
        interval (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ResellerServicePackageChoices]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        org_id=org_id,
        currency=currency,
        interval=interval,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    currency: str | Unset = UNSET,
    interval: str | Unset = UNSET,
) -> Error | ResellerServicePackageChoices | None:
    """Which packages this client's service could move onto, and what each costs you.

     The upgrade/downgrade picker your billing panel renders. Every plan this service could move to, each
    already scored against what the client is actually using, with the refusals applied — so a downgrade
    that would strand them over their own disk or database allowance is reported as ineligible here
    rather than failing when your customer presses the button. Requires `reseller.view`.

    Two prices per option, and they answer different questions. `wholesale_amount_minor` is what **Zinn®
    charges you** for a period of that plan, after your programme's discount. `sell_amount_minor` is
    what **you charge your client** — your own price-list row where you have authored one, otherwise our
    list price plus your default markup. Both are integer minor units with an ISO currency code, and
    both are `null` — never `0` — when the catalogue holds no price in the currency asked for: a zero is
    a number a billing panel will invoice.

    `blocked_reason` is a **stable code, never prose**: `usage_exceeds` · `account_over_limit` ·
    `platform_mismatch` · `no_price` · `unknown_package_type` · `different_target` · `no_package_type`.
    Your panel renders it in your own language. `blocked_detail` carries the numbers behind
    `usage_exceeds` so a screen can say which limit and by how much.

    `changeable: false` means the **surface** is shut whatever plan is chosen, and `reason` says which:
    `no_subscription`, `not_billable`, `no_package_type`, `subscription_not_live`, or `renewal_unpaid`
    (pay first: a renewal is unpaid, so a plan change is refused until it is paid).

    ⛔ `shared_subscription` is **retired** (2026-09-08) and this surface no longer returns it. It shut
    the screen whenever one subscription covered several of a client's sites — which is what a multi-
    site plan is — so a reseller's panel could not offer an upgrade to exactly the clients most likely
    to want one. A plan covering several sites is now moved for all of them together.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        currency (str | Unset):
        interval (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ResellerServicePackageChoices
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            org_id=org_id,
            currency=currency,
            interval=interval,
        )
    ).parsed
