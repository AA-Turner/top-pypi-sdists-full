from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.reseller_currency_policy import ResellerCurrencyPolicy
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
        "url": "/v1/reseller/currencies",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ResellerCurrencyPolicy | None:
    if response.status_code == 200:
        response_200 = ResellerCurrencyPolicy.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ResellerCurrencyPolicy]:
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
) -> Response[Error | ResellerCurrencyPolicy]:
    """The currencies your clients are quoted in.

     Every currency we can charge in, with `offered` saying whether your clients may be quoted in it.
    `offers_all: true` means you have made no choice and your clients get the full set — which is the
    state every programme starts in. `sell_in_currency` is what **you** are priced and settled in, which
    is a different question from what your customers browse in, and it is served only here and never to
    your clients. `switcher: false` removes the currency control from their panel entirely, so every one
    of your clients is quoted in `default_currency`. Requires `reseller.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ResellerCurrencyPolicy]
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
) -> Error | ResellerCurrencyPolicy | None:
    """The currencies your clients are quoted in.

     Every currency we can charge in, with `offered` saying whether your clients may be quoted in it.
    `offers_all: true` means you have made no choice and your clients get the full set — which is the
    state every programme starts in. `sell_in_currency` is what **you** are priced and settled in, which
    is a different question from what your customers browse in, and it is served only here and never to
    your clients. `switcher: false` removes the currency control from their panel entirely, so every one
    of your clients is quoted in `default_currency`. Requires `reseller.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ResellerCurrencyPolicy
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | ResellerCurrencyPolicy]:
    """The currencies your clients are quoted in.

     Every currency we can charge in, with `offered` saying whether your clients may be quoted in it.
    `offers_all: true` means you have made no choice and your clients get the full set — which is the
    state every programme starts in. `sell_in_currency` is what **you** are priced and settled in, which
    is a different question from what your customers browse in, and it is served only here and never to
    your clients. `switcher: false` removes the currency control from their panel entirely, so every one
    of your clients is quoted in `default_currency`. Requires `reseller.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ResellerCurrencyPolicy]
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
) -> Error | ResellerCurrencyPolicy | None:
    """The currencies your clients are quoted in.

     Every currency we can charge in, with `offered` saying whether your clients may be quoted in it.
    `offers_all: true` means you have made no choice and your clients get the full set — which is the
    state every programme starts in. `sell_in_currency` is what **you** are priced and settled in, which
    is a different question from what your customers browse in, and it is served only here and never to
    your clients. `switcher: false` removes the currency control from their panel entirely, so every one
    of your clients is quoted in `default_currency`. Requires `reseller.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ResellerCurrencyPolicy
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
        )
    ).parsed
