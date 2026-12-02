from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_affiliate_account_response_200 import GetAffiliateAccountResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/affiliate",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GetAffiliateAccountResponse200 | None:
    if response.status_code == 200:
        response_200 = GetAffiliateAccountResponse200.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | GetAffiliateAccountResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | GetAffiliateAccountResponse200]:
    """Your affiliate account, your earnings, and the lines you can choose from.

     Gated on `affiliate.view`. Answers `200` with `account: null` when this organisation has not joined
    — "you are not an affiliate yet" is a normal state of a screen every customer can open, not an
    error.

    `totals.by_currency` is grouped by currency and deliberately **not** summed across them: adding 100
    GBP to 100 EUR produces a number that is wrong in both. `plans` is served from the engine rather
    than hardcoded in a console, so a rate the owner changes cannot disagree with the rate a customer
    read before signing up.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetAffiliateAccountResponse200]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Error | GetAffiliateAccountResponse200 | None:
    """Your affiliate account, your earnings, and the lines you can choose from.

     Gated on `affiliate.view`. Answers `200` with `account: null` when this organisation has not joined
    — "you are not an affiliate yet" is a normal state of a screen every customer can open, not an
    error.

    `totals.by_currency` is grouped by currency and deliberately **not** summed across them: adding 100
    GBP to 100 EUR produces a number that is wrong in both. `plans` is served from the engine rather
    than hardcoded in a console, so a rate the owner changes cannot disagree with the rate a customer
    read before signing up.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetAffiliateAccountResponse200
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | GetAffiliateAccountResponse200]:
    """Your affiliate account, your earnings, and the lines you can choose from.

     Gated on `affiliate.view`. Answers `200` with `account: null` when this organisation has not joined
    — "you are not an affiliate yet" is a normal state of a screen every customer can open, not an
    error.

    `totals.by_currency` is grouped by currency and deliberately **not** summed across them: adding 100
    GBP to 100 EUR produces a number that is wrong in both. `plans` is served from the engine rather
    than hardcoded in a console, so a rate the owner changes cannot disagree with the rate a customer
    read before signing up.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetAffiliateAccountResponse200]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Error | GetAffiliateAccountResponse200 | None:
    """Your affiliate account, your earnings, and the lines you can choose from.

     Gated on `affiliate.view`. Answers `200` with `account: null` when this organisation has not joined
    — "you are not an affiliate yet" is a normal state of a screen every customer can open, not an
    error.

    `totals.by_currency` is grouped by currency and deliberately **not** summed across them: adding 100
    GBP to 100 EUR produces a number that is wrong in both. `plans` is served from the engine rather
    than hardcoded in a console, so a rate the owner changes cannot disagree with the rate a customer
    read before signing up.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetAffiliateAccountResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
        )
    ).parsed
