from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.marketplace_vendor_profile import MarketplaceVendorProfile
from ...models.marketplace_vendor_registration import MarketplaceVendorRegistration
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: MarketplaceVendorRegistration,
    x_zinn_org: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(x_zinn_org, Unset):
        headers["X-Zinn-Org"] = str(x_zinn_org)

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/marketplace/vendor/profile",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MarketplaceVendorProfile | None:
    if response.status_code == 200:
        response_200 = MarketplaceVendorProfile.from_dict(response.json())

        return response_200

    if response.status_code == 201:
        response_201 = MarketplaceVendorProfile.from_dict(response.json())

        return response_201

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
) -> Response[Error | MarketplaceVendorProfile]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: MarketplaceVendorRegistration,
    x_zinn_org: UUID | Unset = UNSET,
) -> Response[Error | MarketplaceVendorProfile]:
    """Become a Zinner®.

     Requires `marketplace.sell` in the seller's organisation. Self-service registration — until M1 a
    vendor row could only be created by staff in admin, which is a marketplace whose seller half is
    reachable only by asking us.

    ⭐ **Idempotent.** An org that is already registered gets `200` and its existing row, never a `409`:
    two members of one org pressing the button is an ordinary event.

    ⛔⛔ **The organisation registered is the one the request targets**: body `org_id`, else `X-Zinn-Org`,
    validated against the caller's scope — a named organisation the caller cannot act in is `403
    ORG_OUT_OF_SCOPE`, never re-routed. With none named it is the API key's org, else the caller's one
    direct membership, else the one org in scope; anything else is `422 ORG_REQUIRED` rather than a
    guess (it used to take the first org by sorted id). ⛔ The row is always created `registered` and
    never first-party: registering is not approval, and approval is not verification.

    ⛔⛔ **Selling moved to Zinn Hub®.** A NEW registration is refused `422` with detail code
    `MOVED_TO_ZINNHUB` and a message naming https://zinnhub.com/sell/; no row is created. An org that is
    already registered still gets `200` and its existing row.

    Args:
        x_zinn_org (UUID | Unset):
        body (MarketplaceVendorRegistration):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceVendorProfile]
    """

    kwargs = _get_kwargs(
        body=body,
        x_zinn_org=x_zinn_org,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: MarketplaceVendorRegistration,
    x_zinn_org: UUID | Unset = UNSET,
) -> Error | MarketplaceVendorProfile | None:
    """Become a Zinner®.

     Requires `marketplace.sell` in the seller's organisation. Self-service registration — until M1 a
    vendor row could only be created by staff in admin, which is a marketplace whose seller half is
    reachable only by asking us.

    ⭐ **Idempotent.** An org that is already registered gets `200` and its existing row, never a `409`:
    two members of one org pressing the button is an ordinary event.

    ⛔⛔ **The organisation registered is the one the request targets**: body `org_id`, else `X-Zinn-Org`,
    validated against the caller's scope — a named organisation the caller cannot act in is `403
    ORG_OUT_OF_SCOPE`, never re-routed. With none named it is the API key's org, else the caller's one
    direct membership, else the one org in scope; anything else is `422 ORG_REQUIRED` rather than a
    guess (it used to take the first org by sorted id). ⛔ The row is always created `registered` and
    never first-party: registering is not approval, and approval is not verification.

    ⛔⛔ **Selling moved to Zinn Hub®.** A NEW registration is refused `422` with detail code
    `MOVED_TO_ZINNHUB` and a message naming https://zinnhub.com/sell/; no row is created. An org that is
    already registered still gets `200` and its existing row.

    Args:
        x_zinn_org (UUID | Unset):
        body (MarketplaceVendorRegistration):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceVendorProfile
    """

    return sync_detailed(
        client=client,
        body=body,
        x_zinn_org=x_zinn_org,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: MarketplaceVendorRegistration,
    x_zinn_org: UUID | Unset = UNSET,
) -> Response[Error | MarketplaceVendorProfile]:
    """Become a Zinner®.

     Requires `marketplace.sell` in the seller's organisation. Self-service registration — until M1 a
    vendor row could only be created by staff in admin, which is a marketplace whose seller half is
    reachable only by asking us.

    ⭐ **Idempotent.** An org that is already registered gets `200` and its existing row, never a `409`:
    two members of one org pressing the button is an ordinary event.

    ⛔⛔ **The organisation registered is the one the request targets**: body `org_id`, else `X-Zinn-Org`,
    validated against the caller's scope — a named organisation the caller cannot act in is `403
    ORG_OUT_OF_SCOPE`, never re-routed. With none named it is the API key's org, else the caller's one
    direct membership, else the one org in scope; anything else is `422 ORG_REQUIRED` rather than a
    guess (it used to take the first org by sorted id). ⛔ The row is always created `registered` and
    never first-party: registering is not approval, and approval is not verification.

    ⛔⛔ **Selling moved to Zinn Hub®.** A NEW registration is refused `422` with detail code
    `MOVED_TO_ZINNHUB` and a message naming https://zinnhub.com/sell/; no row is created. An org that is
    already registered still gets `200` and its existing row.

    Args:
        x_zinn_org (UUID | Unset):
        body (MarketplaceVendorRegistration):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceVendorProfile]
    """

    kwargs = _get_kwargs(
        body=body,
        x_zinn_org=x_zinn_org,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: MarketplaceVendorRegistration,
    x_zinn_org: UUID | Unset = UNSET,
) -> Error | MarketplaceVendorProfile | None:
    """Become a Zinner®.

     Requires `marketplace.sell` in the seller's organisation. Self-service registration — until M1 a
    vendor row could only be created by staff in admin, which is a marketplace whose seller half is
    reachable only by asking us.

    ⭐ **Idempotent.** An org that is already registered gets `200` and its existing row, never a `409`:
    two members of one org pressing the button is an ordinary event.

    ⛔⛔ **The organisation registered is the one the request targets**: body `org_id`, else `X-Zinn-Org`,
    validated against the caller's scope — a named organisation the caller cannot act in is `403
    ORG_OUT_OF_SCOPE`, never re-routed. With none named it is the API key's org, else the caller's one
    direct membership, else the one org in scope; anything else is `422 ORG_REQUIRED` rather than a
    guess (it used to take the first org by sorted id). ⛔ The row is always created `registered` and
    never first-party: registering is not approval, and approval is not verification.

    ⛔⛔ **Selling moved to Zinn Hub®.** A NEW registration is refused `422` with detail code
    `MOVED_TO_ZINNHUB` and a message naming https://zinnhub.com/sell/; no row is created. An org that is
    already registered still gets `200` and its existing row.

    Args:
        x_zinn_org (UUID | Unset):
        body (MarketplaceVendorRegistration):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceVendorProfile
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            x_zinn_org=x_zinn_org,
        )
    ).parsed
