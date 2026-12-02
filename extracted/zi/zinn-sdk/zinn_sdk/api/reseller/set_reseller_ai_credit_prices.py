from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.reseller_ai_price_write import ResellerAiPriceWrite
from ...models.set_reseller_ai_credit_prices_response_200 import SetResellerAiCreditPricesResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: list[ResellerAiPriceWrite],
    currency: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    params: dict[str, Any] = {}

    params["currency"] = currency

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/reseller/ai/credits/prices",
        "params": params,
    }

    _kwargs["json"] = []
    for body_item_data in body:
        body_item = body_item_data.to_dict()
        _kwargs["json"].append(body_item)

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SetResellerAiCreditPricesResponse200 | None:
    if response.status_code == 200:
        response_200 = SetResellerAiCreditPricesResponse200.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SetResellerAiCreditPricesResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: list[ResellerAiPriceWrite],
    currency: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | SetResellerAiCreditPricesResponse200]:
    """What YOUR clients pay for AI credit.

     Accepts the whole ladder in one request, so re-pricing four rungs is one change rather than four.

    A `price_minor` of `null` **resets that pack to Zinn®'s price** and deletes your override — which is
    not the same as copying our number: an override stops tracking our list the moment we re-price, and
    an absent row cannot go stale. A zero or a negative price is refused rather than treated as a reset,
    because a magic value in a money API deletes a price by fat-finger. Requires `reseller.manage`.

    Args:
        currency (str | Unset):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (list[ResellerAiPriceWrite]):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SetResellerAiCreditPricesResponse200]
    """

    kwargs = _get_kwargs(
        body=body,
        currency=currency,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: list[ResellerAiPriceWrite],
    currency: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Error | SetResellerAiCreditPricesResponse200 | None:
    """What YOUR clients pay for AI credit.

     Accepts the whole ladder in one request, so re-pricing four rungs is one change rather than four.

    A `price_minor` of `null` **resets that pack to Zinn®'s price** and deletes your override — which is
    not the same as copying our number: an override stops tracking our list the moment we re-price, and
    an absent row cannot go stale. A zero or a negative price is refused rather than treated as a reset,
    because a magic value in a money API deletes a price by fat-finger. Requires `reseller.manage`.

    Args:
        currency (str | Unset):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (list[ResellerAiPriceWrite]):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SetResellerAiCreditPricesResponse200
    """

    return sync_detailed(
        client=client,
        body=body,
        currency=currency,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: list[ResellerAiPriceWrite],
    currency: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | SetResellerAiCreditPricesResponse200]:
    """What YOUR clients pay for AI credit.

     Accepts the whole ladder in one request, so re-pricing four rungs is one change rather than four.

    A `price_minor` of `null` **resets that pack to Zinn®'s price** and deletes your override — which is
    not the same as copying our number: an override stops tracking our list the moment we re-price, and
    an absent row cannot go stale. A zero or a negative price is refused rather than treated as a reset,
    because a magic value in a money API deletes a price by fat-finger. Requires `reseller.manage`.

    Args:
        currency (str | Unset):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (list[ResellerAiPriceWrite]):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SetResellerAiCreditPricesResponse200]
    """

    kwargs = _get_kwargs(
        body=body,
        currency=currency,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: list[ResellerAiPriceWrite],
    currency: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Error | SetResellerAiCreditPricesResponse200 | None:
    """What YOUR clients pay for AI credit.

     Accepts the whole ladder in one request, so re-pricing four rungs is one change rather than four.

    A `price_minor` of `null` **resets that pack to Zinn®'s price** and deletes your override — which is
    not the same as copying our number: an override stops tracking our list the moment we re-price, and
    an absent row cannot go stale. A zero or a negative price is refused rather than treated as a reset,
    because a magic value in a money API deletes a price by fat-finger. Requires `reseller.manage`.

    Args:
        currency (str | Unset):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (list[ResellerAiPriceWrite]):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SetResellerAiCreditPricesResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            currency=currency,
            org_id=org_id,
        )
    ).parsed
