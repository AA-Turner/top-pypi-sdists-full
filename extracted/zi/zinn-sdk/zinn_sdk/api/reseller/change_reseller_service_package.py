from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.reseller_service_package import ResellerServicePackage
from ...models.reseller_service_package_change import ResellerServicePackageChange
from ...types import UNSET, Response, Unset


def _get_kwargs(
    site_id: UUID,
    *,
    body: ResellerServicePackageChange,
    org_id: UUID | Unset = UNSET,
    currency: str | Unset = UNSET,
    interval: str | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params["currency"] = currency

    params["interval"] = interval

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/reseller/services/{site_id}/package".format(
            site_id=quote(str(site_id), safe=""),
        ),
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ResellerServicePackage | None:
    if response.status_code == 200:
        response_200 = ResellerServicePackage.from_dict(response.json())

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ResellerServicePackage]:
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
    body: ResellerServicePackageChange,
    org_id: UUID | Unset = UNSET,
    currency: str | Unset = UNSET,
    interval: str | Unset = UNSET,
) -> Response[Error | ResellerServicePackage]:
    """Move this client's service onto another package.

     Performs the upgrade or downgrade your panel just sold. The vendor package is moved, the client's
    entitlements follow it, and on our own fleet the box is given the new plan's quota. Requires
    `reseller.provision`.

    ⛔ **Your client is not charged by us, and cannot be.** Under a reseller programme Zinn® bills *you*
    — the new plan appears on your next wholesale statement, because that statement is built from your
    clients' live subscriptions — and you bill your client through your own panel, which has already
    taken their money for this upgrade. There is no second charge and no card is touched. That is why
    this operation exists beside `changeSitePlan` rather than instead of it: the customer-facing one
    mints an order against the client organization, which under a reseller holds no payment instrument
    at all.

    Takes a plan **code**, not a version id. A code is what your admin typed into the product's module
    settings and it stays valid for years; the engine always resolves the newest active version of it,
    so a plan we have since re-priced cannot be bought at its old price by a panel nobody has updated.

    Every refusal `listResellerServicePackages` reports is applied again here on fresh numbers, so a
    downgrade that has become unsafe since the picker was rendered is still refused. Repeating an
    identical request is safe and is the documented recovery: each step is idempotent, and a service
    already on the target plan is a `422` saying so rather than a second move.

    `422` for an unknown plan code, for a plan on a different product line or infrastructure, and for a
    downgrade the client's usage does not fit. `503` when the hosting platform behind the service cannot
    change a package type at all. `404` for a service that is not one of your clients'.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        currency (str | Unset):
        interval (str | Unset):
        body (ResellerServicePackageChange):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ResellerServicePackage]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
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
    body: ResellerServicePackageChange,
    org_id: UUID | Unset = UNSET,
    currency: str | Unset = UNSET,
    interval: str | Unset = UNSET,
) -> Error | ResellerServicePackage | None:
    """Move this client's service onto another package.

     Performs the upgrade or downgrade your panel just sold. The vendor package is moved, the client's
    entitlements follow it, and on our own fleet the box is given the new plan's quota. Requires
    `reseller.provision`.

    ⛔ **Your client is not charged by us, and cannot be.** Under a reseller programme Zinn® bills *you*
    — the new plan appears on your next wholesale statement, because that statement is built from your
    clients' live subscriptions — and you bill your client through your own panel, which has already
    taken their money for this upgrade. There is no second charge and no card is touched. That is why
    this operation exists beside `changeSitePlan` rather than instead of it: the customer-facing one
    mints an order against the client organization, which under a reseller holds no payment instrument
    at all.

    Takes a plan **code**, not a version id. A code is what your admin typed into the product's module
    settings and it stays valid for years; the engine always resolves the newest active version of it,
    so a plan we have since re-priced cannot be bought at its old price by a panel nobody has updated.

    Every refusal `listResellerServicePackages` reports is applied again here on fresh numbers, so a
    downgrade that has become unsafe since the picker was rendered is still refused. Repeating an
    identical request is safe and is the documented recovery: each step is idempotent, and a service
    already on the target plan is a `422` saying so rather than a second move.

    `422` for an unknown plan code, for a plan on a different product line or infrastructure, and for a
    downgrade the client's usage does not fit. `503` when the hosting platform behind the service cannot
    change a package type at all. `404` for a service that is not one of your clients'.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        currency (str | Unset):
        interval (str | Unset):
        body (ResellerServicePackageChange):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ResellerServicePackage
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
        body=body,
        org_id=org_id,
        currency=currency,
        interval=interval,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ResellerServicePackageChange,
    org_id: UUID | Unset = UNSET,
    currency: str | Unset = UNSET,
    interval: str | Unset = UNSET,
) -> Response[Error | ResellerServicePackage]:
    """Move this client's service onto another package.

     Performs the upgrade or downgrade your panel just sold. The vendor package is moved, the client's
    entitlements follow it, and on our own fleet the box is given the new plan's quota. Requires
    `reseller.provision`.

    ⛔ **Your client is not charged by us, and cannot be.** Under a reseller programme Zinn® bills *you*
    — the new plan appears on your next wholesale statement, because that statement is built from your
    clients' live subscriptions — and you bill your client through your own panel, which has already
    taken their money for this upgrade. There is no second charge and no card is touched. That is why
    this operation exists beside `changeSitePlan` rather than instead of it: the customer-facing one
    mints an order against the client organization, which under a reseller holds no payment instrument
    at all.

    Takes a plan **code**, not a version id. A code is what your admin typed into the product's module
    settings and it stays valid for years; the engine always resolves the newest active version of it,
    so a plan we have since re-priced cannot be bought at its old price by a panel nobody has updated.

    Every refusal `listResellerServicePackages` reports is applied again here on fresh numbers, so a
    downgrade that has become unsafe since the picker was rendered is still refused. Repeating an
    identical request is safe and is the documented recovery: each step is idempotent, and a service
    already on the target plan is a `422` saying so rather than a second move.

    `422` for an unknown plan code, for a plan on a different product line or infrastructure, and for a
    downgrade the client's usage does not fit. `503` when the hosting platform behind the service cannot
    change a package type at all. `404` for a service that is not one of your clients'.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        currency (str | Unset):
        interval (str | Unset):
        body (ResellerServicePackageChange):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ResellerServicePackage]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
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
    body: ResellerServicePackageChange,
    org_id: UUID | Unset = UNSET,
    currency: str | Unset = UNSET,
    interval: str | Unset = UNSET,
) -> Error | ResellerServicePackage | None:
    """Move this client's service onto another package.

     Performs the upgrade or downgrade your panel just sold. The vendor package is moved, the client's
    entitlements follow it, and on our own fleet the box is given the new plan's quota. Requires
    `reseller.provision`.

    ⛔ **Your client is not charged by us, and cannot be.** Under a reseller programme Zinn® bills *you*
    — the new plan appears on your next wholesale statement, because that statement is built from your
    clients' live subscriptions — and you bill your client through your own panel, which has already
    taken their money for this upgrade. There is no second charge and no card is touched. That is why
    this operation exists beside `changeSitePlan` rather than instead of it: the customer-facing one
    mints an order against the client organization, which under a reseller holds no payment instrument
    at all.

    Takes a plan **code**, not a version id. A code is what your admin typed into the product's module
    settings and it stays valid for years; the engine always resolves the newest active version of it,
    so a plan we have since re-priced cannot be bought at its old price by a panel nobody has updated.

    Every refusal `listResellerServicePackages` reports is applied again here on fresh numbers, so a
    downgrade that has become unsafe since the picker was rendered is still refused. Repeating an
    identical request is safe and is the documented recovery: each step is idempotent, and a service
    already on the target plan is a `422` saying so rather than a second move.

    `422` for an unknown plan code, for a plan on a different product line or infrastructure, and for a
    downgrade the client's usage does not fit. `503` when the hosting platform behind the service cannot
    change a package type at all. `404` for a service that is not one of your clients'.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        currency (str | Unset):
        interval (str | Unset):
        body (ResellerServicePackageChange):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ResellerServicePackage
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
            org_id=org_id,
            currency=currency,
            interval=interval,
        )
    ).parsed
