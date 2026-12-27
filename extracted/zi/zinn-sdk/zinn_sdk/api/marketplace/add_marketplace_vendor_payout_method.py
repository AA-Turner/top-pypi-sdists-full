from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.marketplace_payout_method import MarketplacePayoutMethod
from ...models.marketplace_payout_method_create import MarketplacePayoutMethodCreate
from ...types import Response


def _get_kwargs(
    *,
    body: MarketplacePayoutMethodCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/marketplace/vendor/payout-methods",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MarketplacePayoutMethod | None:
    if response.status_code == 201:
        response_201 = MarketplacePayoutMethod.from_dict(response.json())

        return response_201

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | MarketplacePayoutMethod]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: MarketplacePayoutMethodCreate,
) -> Response[Error | MarketplacePayoutMethod]:
    """Propose a destination to be paid at.

     Requires `billing.payment.manage` in your organisation. The row is created **unverified** and can
    receive nothing: only staff verification makes it payable, and then only after the 48-hour cooling-
    off.

    ⛔⛔ **A change of destination is a new row, never an edit** — there is deliberately no endpoint that
    changes `destination` on an existing one.: *"Change of payout details is the account-takeover cash-
    out route, and must be treated as one."* Editing a verified row would keep its verified state and
    its long-expired hold while pointing the money somewhere nobody looked at.

    ⭐ Re-adding a destination the seller already has returns the existing row rather than minting a
    second one — otherwise "change it and change it back" resets the cooling-off clock in two requests.

    ⛔ The **network** is its own field, not part of the address. Sending USDT TRC20 to a BEP20 address
    loses the money irrecoverably, so the same address on two networks is two destinations, each earning
    its own proof and its own hold.

    Args:
        body (MarketplacePayoutMethodCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplacePayoutMethod]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: MarketplacePayoutMethodCreate,
) -> Error | MarketplacePayoutMethod | None:
    """Propose a destination to be paid at.

     Requires `billing.payment.manage` in your organisation. The row is created **unverified** and can
    receive nothing: only staff verification makes it payable, and then only after the 48-hour cooling-
    off.

    ⛔⛔ **A change of destination is a new row, never an edit** — there is deliberately no endpoint that
    changes `destination` on an existing one.: *"Change of payout details is the account-takeover cash-
    out route, and must be treated as one."* Editing a verified row would keep its verified state and
    its long-expired hold while pointing the money somewhere nobody looked at.

    ⭐ Re-adding a destination the seller already has returns the existing row rather than minting a
    second one — otherwise "change it and change it back" resets the cooling-off clock in two requests.

    ⛔ The **network** is its own field, not part of the address. Sending USDT TRC20 to a BEP20 address
    loses the money irrecoverably, so the same address on two networks is two destinations, each earning
    its own proof and its own hold.

    Args:
        body (MarketplacePayoutMethodCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplacePayoutMethod
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: MarketplacePayoutMethodCreate,
) -> Response[Error | MarketplacePayoutMethod]:
    """Propose a destination to be paid at.

     Requires `billing.payment.manage` in your organisation. The row is created **unverified** and can
    receive nothing: only staff verification makes it payable, and then only after the 48-hour cooling-
    off.

    ⛔⛔ **A change of destination is a new row, never an edit** — there is deliberately no endpoint that
    changes `destination` on an existing one.: *"Change of payout details is the account-takeover cash-
    out route, and must be treated as one."* Editing a verified row would keep its verified state and
    its long-expired hold while pointing the money somewhere nobody looked at.

    ⭐ Re-adding a destination the seller already has returns the existing row rather than minting a
    second one — otherwise "change it and change it back" resets the cooling-off clock in two requests.

    ⛔ The **network** is its own field, not part of the address. Sending USDT TRC20 to a BEP20 address
    loses the money irrecoverably, so the same address on two networks is two destinations, each earning
    its own proof and its own hold.

    Args:
        body (MarketplacePayoutMethodCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplacePayoutMethod]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: MarketplacePayoutMethodCreate,
) -> Error | MarketplacePayoutMethod | None:
    """Propose a destination to be paid at.

     Requires `billing.payment.manage` in your organisation. The row is created **unverified** and can
    receive nothing: only staff verification makes it payable, and then only after the 48-hour cooling-
    off.

    ⛔⛔ **A change of destination is a new row, never an edit** — there is deliberately no endpoint that
    changes `destination` on an existing one.: *"Change of payout details is the account-takeover cash-
    out route, and must be treated as one."* Editing a verified row would keep its verified state and
    its long-expired hold while pointing the money somewhere nobody looked at.

    ⭐ Re-adding a destination the seller already has returns the existing row rather than minting a
    second one — otherwise "change it and change it back" resets the cooling-off clock in two requests.

    ⛔ The **network** is its own field, not part of the address. Sending USDT TRC20 to a BEP20 address
    loses the money irrecoverably, so the same address on two networks is two destinations, each earning
    its own proof and its own hold.

    Args:
        body (MarketplacePayoutMethodCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplacePayoutMethod
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
