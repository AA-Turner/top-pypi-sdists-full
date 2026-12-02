from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.marketplace_payout_ceilings_update import MarketplacePayoutCeilingsUpdate
from ...models.marketplace_payout_settings import MarketplacePayoutSettings
from ...types import Response


def _get_kwargs(
    *,
    body: MarketplacePayoutCeilingsUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/admin/marketplace/payout-settings",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MarketplacePayoutSettings | None:
    if response.status_code == 200:
        response_200 = MarketplacePayoutSettings.from_dict(response.json())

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
) -> Response[Error | MarketplacePayoutSettings]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: MarketplacePayoutCeilingsUpdate,
) -> Response[Error | MarketplacePayoutSettings]:
    """Raise or lower a payout ceiling.

     ⛔⛔ These are load-bearing, not belt-and-braces. docs/82 §7d: wallet whitelisting is OFF by owner
    ruling, so the payment provider stops nothing — these two numbers plus a verified destination row
    are what stand between a compromised payout credential and the whole custody balance.

    Takes the **commission** permission rather than the general marketplace one: raising a payout
    ceiling is a money authority in the same class as repricing every future sale, which docs/78 §10
    says no department role holds. Every change is audit-logged with the before AND after values — "who
    raised it, from what, to what" is the question asked after a payout that should not have gone out.

    A per-payout ceiling above the per-run ceiling is refused: the per-payout number could then never
    bind, so an operator who edited the wrong field would believe they had a cap while nothing enforced
    one.

    Args:
        body (MarketplacePayoutCeilingsUpdate): Any of the fields. Whole minor units — 500000 is
            $5,000. `automation` edits the automation row; `rails` edits each rail's LIVE SWITCH
            (`payout_mode`) and fee rows — ⚖️ a cash rail goes `automated` only after its staff test
            payout succeeded (owner, 2026-10-25).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplacePayoutSettings]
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
    body: MarketplacePayoutCeilingsUpdate,
) -> Error | MarketplacePayoutSettings | None:
    """Raise or lower a payout ceiling.

     ⛔⛔ These are load-bearing, not belt-and-braces. docs/82 §7d: wallet whitelisting is OFF by owner
    ruling, so the payment provider stops nothing — these two numbers plus a verified destination row
    are what stand between a compromised payout credential and the whole custody balance.

    Takes the **commission** permission rather than the general marketplace one: raising a payout
    ceiling is a money authority in the same class as repricing every future sale, which docs/78 §10
    says no department role holds. Every change is audit-logged with the before AND after values — "who
    raised it, from what, to what" is the question asked after a payout that should not have gone out.

    A per-payout ceiling above the per-run ceiling is refused: the per-payout number could then never
    bind, so an operator who edited the wrong field would believe they had a cap while nothing enforced
    one.

    Args:
        body (MarketplacePayoutCeilingsUpdate): Any of the fields. Whole minor units — 500000 is
            $5,000. `automation` edits the automation row; `rails` edits each rail's LIVE SWITCH
            (`payout_mode`) and fee rows — ⚖️ a cash rail goes `automated` only after its staff test
            payout succeeded (owner, 2026-10-25).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplacePayoutSettings
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: MarketplacePayoutCeilingsUpdate,
) -> Response[Error | MarketplacePayoutSettings]:
    """Raise or lower a payout ceiling.

     ⛔⛔ These are load-bearing, not belt-and-braces. docs/82 §7d: wallet whitelisting is OFF by owner
    ruling, so the payment provider stops nothing — these two numbers plus a verified destination row
    are what stand between a compromised payout credential and the whole custody balance.

    Takes the **commission** permission rather than the general marketplace one: raising a payout
    ceiling is a money authority in the same class as repricing every future sale, which docs/78 §10
    says no department role holds. Every change is audit-logged with the before AND after values — "who
    raised it, from what, to what" is the question asked after a payout that should not have gone out.

    A per-payout ceiling above the per-run ceiling is refused: the per-payout number could then never
    bind, so an operator who edited the wrong field would believe they had a cap while nothing enforced
    one.

    Args:
        body (MarketplacePayoutCeilingsUpdate): Any of the fields. Whole minor units — 500000 is
            $5,000. `automation` edits the automation row; `rails` edits each rail's LIVE SWITCH
            (`payout_mode`) and fee rows — ⚖️ a cash rail goes `automated` only after its staff test
            payout succeeded (owner, 2026-10-25).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplacePayoutSettings]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: MarketplacePayoutCeilingsUpdate,
) -> Error | MarketplacePayoutSettings | None:
    """Raise or lower a payout ceiling.

     ⛔⛔ These are load-bearing, not belt-and-braces. docs/82 §7d: wallet whitelisting is OFF by owner
    ruling, so the payment provider stops nothing — these two numbers plus a verified destination row
    are what stand between a compromised payout credential and the whole custody balance.

    Takes the **commission** permission rather than the general marketplace one: raising a payout
    ceiling is a money authority in the same class as repricing every future sale, which docs/78 §10
    says no department role holds. Every change is audit-logged with the before AND after values — "who
    raised it, from what, to what" is the question asked after a payout that should not have gone out.

    A per-payout ceiling above the per-run ceiling is refused: the per-payout number could then never
    bind, so an operator who edited the wrong field would believe they had a cap while nothing enforced
    one.

    Args:
        body (MarketplacePayoutCeilingsUpdate): Any of the fields. Whole minor units — 500000 is
            $5,000. `automation` edits the automation row; `rails` edits each rail's LIVE SWITCH
            (`payout_mode`) and fee rows — ⚖️ a cash rail goes `automated` only after its staff test
            payout succeeded (owner, 2026-10-25).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplacePayoutSettings
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
