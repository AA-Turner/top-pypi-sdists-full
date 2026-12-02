from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.billing_market_rule import BillingMarketRule
from ...models.billing_market_rule_write import BillingMarketRuleWrite
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: BillingMarketRuleWrite,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/admin/billing-market-rules",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> BillingMarketRule | Error | None:
    if response.status_code == 200:
        response_200 = BillingMarketRule.from_dict(response.json())

        return response_200

    if response.status_code == 201:
        response_201 = BillingMarketRule.from_dict(response.json())

        return response_201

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
) -> Response[BillingMarketRule | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: BillingMarketRuleWrite,
) -> Response[BillingMarketRule | Error]:
    """Set one market's rebilling policy.

     Writes ONE country and takes the whole row. There is deliberately no bulk endpoint: a mistake here
    silently stops us collecting money from a whole market, and the blast radius of a typo in a list is
    every country in it. Takes effect on the next renewal pass — the rule cache is invalidated by this
    call, so there is no second switch.

    Args:
        body (BillingMarketRuleWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BillingMarketRule | Error]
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
    body: BillingMarketRuleWrite,
) -> BillingMarketRule | Error | None:
    """Set one market's rebilling policy.

     Writes ONE country and takes the whole row. There is deliberately no bulk endpoint: a mistake here
    silently stops us collecting money from a whole market, and the blast radius of a typo in a list is
    every country in it. Takes effect on the next renewal pass — the rule cache is invalidated by this
    call, so there is no second switch.

    Args:
        body (BillingMarketRuleWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BillingMarketRule | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: BillingMarketRuleWrite,
) -> Response[BillingMarketRule | Error]:
    """Set one market's rebilling policy.

     Writes ONE country and takes the whole row. There is deliberately no bulk endpoint: a mistake here
    silently stops us collecting money from a whole market, and the blast radius of a typo in a list is
    every country in it. Takes effect on the next renewal pass — the rule cache is invalidated by this
    call, so there is no second switch.

    Args:
        body (BillingMarketRuleWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BillingMarketRule | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: BillingMarketRuleWrite,
) -> BillingMarketRule | Error | None:
    """Set one market's rebilling policy.

     Writes ONE country and takes the whole row. There is deliberately no bulk endpoint: a mistake here
    silently stops us collecting money from a whole market, and the blast radius of a typo in a list is
    every country in it. Takes effect on the next renewal pass — the rule cache is invalidated by this
    call, so there is no second switch.

    Args:
        body (BillingMarketRuleWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BillingMarketRule | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
