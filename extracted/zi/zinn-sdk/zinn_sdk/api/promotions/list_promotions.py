from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.promotion_feed import PromotionFeed
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    locale: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["locale"] = locale

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/promotions",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | PromotionFeed | None:
    if response.status_code == 200:
        response_200 = PromotionFeed.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | PromotionFeed]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | PromotionFeed]:
    """Promotions the signed-in organisation may redeem now.

     The same eligibility the checkout enforces (trial state, an owned product line or application, a
    private test-org list), minus promotions this organisation already redeemed. Drives the dashboard's
    trial nudges and offer cards.

    Args:
        locale (str | Unset):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PromotionFeed]
    """

    kwargs = _get_kwargs(
        locale=locale,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Error | PromotionFeed | None:
    """Promotions the signed-in organisation may redeem now.

     The same eligibility the checkout enforces (trial state, an owned product line or application, a
    private test-org list), minus promotions this organisation already redeemed. Drives the dashboard's
    trial nudges and offer cards.

    Args:
        locale (str | Unset):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PromotionFeed
    """

    return sync_detailed(
        client=client,
        locale=locale,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | PromotionFeed]:
    """Promotions the signed-in organisation may redeem now.

     The same eligibility the checkout enforces (trial state, an owned product line or application, a
    private test-org list), minus promotions this organisation already redeemed. Drives the dashboard's
    trial nudges and offer cards.

    Args:
        locale (str | Unset):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PromotionFeed]
    """

    kwargs = _get_kwargs(
        locale=locale,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Error | PromotionFeed | None:
    """Promotions the signed-in organisation may redeem now.

     The same eligibility the checkout enforces (trial state, an owned product line or application, a
    private test-org list), minus promotions this organisation already redeemed. Drives the dashboard's
    trial nudges and offer cards.

    Args:
        locale (str | Unset):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PromotionFeed
    """

    return (
        await asyncio_detailed(
            client=client,
            locale=locale,
            org_id=org_id,
        )
    ).parsed
