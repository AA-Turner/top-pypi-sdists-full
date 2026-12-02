from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.billing_market_rule_list import BillingMarketRuleList
from ...models.error import Error
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/billing-market-rules",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> BillingMarketRuleList | Error | None:
    if response.status_code == 200:
        response_200 = BillingMarketRuleList.from_dict(response.json())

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
) -> Response[BillingMarketRuleList | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[BillingMarketRuleList | Error]:
    """Markets that forbid an off-session (merchant-initiated) rebill.

     ⚖️ Owner ruling 2026-08-24. Which markets permit automatic rebilling is an **operator-editable
    table**, not a constant in code: every entry is a claim about payment regulation frozen at the
    moment it was written, and a constant needs a deploy — and a review, and a lane — to correct. By
    then a customer in that market has already been walked through a decline ladder for a charge nobody
    was allowed to make.

    Each row carries `orgs_affected`, so an operator restricting a market can see how many paying
    customers they are moving onto manual renewal before they save.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BillingMarketRuleList | Error]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> BillingMarketRuleList | Error | None:
    """Markets that forbid an off-session (merchant-initiated) rebill.

     ⚖️ Owner ruling 2026-08-24. Which markets permit automatic rebilling is an **operator-editable
    table**, not a constant in code: every entry is a claim about payment regulation frozen at the
    moment it was written, and a constant needs a deploy — and a review, and a lane — to correct. By
    then a customer in that market has already been walked through a decline ladder for a charge nobody
    was allowed to make.

    Each row carries `orgs_affected`, so an operator restricting a market can see how many paying
    customers they are moving onto manual renewal before they save.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BillingMarketRuleList | Error
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[BillingMarketRuleList | Error]:
    """Markets that forbid an off-session (merchant-initiated) rebill.

     ⚖️ Owner ruling 2026-08-24. Which markets permit automatic rebilling is an **operator-editable
    table**, not a constant in code: every entry is a claim about payment regulation frozen at the
    moment it was written, and a constant needs a deploy — and a review, and a lane — to correct. By
    then a customer in that market has already been walked through a decline ladder for a charge nobody
    was allowed to make.

    Each row carries `orgs_affected`, so an operator restricting a market can see how many paying
    customers they are moving onto manual renewal before they save.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BillingMarketRuleList | Error]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> BillingMarketRuleList | Error | None:
    """Markets that forbid an off-session (merchant-initiated) rebill.

     ⚖️ Owner ruling 2026-08-24. Which markets permit automatic rebilling is an **operator-editable
    table**, not a constant in code: every entry is a claim about payment regulation frozen at the
    moment it was written, and a constant needs a deploy — and a review, and a lane — to correct. By
    then a customer in that market has already been walked through a decline ladder for a charge nobody
    was allowed to make.

    Each row carries `orgs_affected`, so an operator restricting a market can see how many paying
    customers they are moving onto manual renewal before they save.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BillingMarketRuleList | Error
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
