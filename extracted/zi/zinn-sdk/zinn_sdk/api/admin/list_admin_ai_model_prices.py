from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_ai_model_prices import AdminAiModelPrices
from ...models.error import Error
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/ai/model-prices",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminAiModelPrices | Error | None:
    if response.status_code == 200:
        response_200 = AdminAiModelPrices.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AdminAiModelPrices | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdminAiModelPrices | Error]:
    """What every AI model we can offer costs, and how old that figure is (staff).

     The platform's **one** AI model price table, in USD per million tokens, with the date each figure
    was read from the vendor and which ranked source answered — an operator's own figure, the nightly
    vendor refresh, the shipped table, or a dated snapshot inheriting its alias's price.

    `unpriced` is the field that makes this screen worth opening. Every customer-facing surface
    **withholds** a model it cannot price — the owner's ruling of 2026-09-09, *"it can never say
    unknown"* — and a withheld model is invisible from the outside, indistinguishable from one the
    catalogue never held. This is the only place it appears, and it is the operator's working list:
    price these, or nobody can use them.

    Prices are strings, not numbers, because they are exact decimals to six places and JSON has one
    number type. Requires staff + `plans.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminAiModelPrices | Error]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> AdminAiModelPrices | Error | None:
    """What every AI model we can offer costs, and how old that figure is (staff).

     The platform's **one** AI model price table, in USD per million tokens, with the date each figure
    was read from the vendor and which ranked source answered — an operator's own figure, the nightly
    vendor refresh, the shipped table, or a dated snapshot inheriting its alias's price.

    `unpriced` is the field that makes this screen worth opening. Every customer-facing surface
    **withholds** a model it cannot price — the owner's ruling of 2026-09-09, *"it can never say
    unknown"* — and a withheld model is invisible from the outside, indistinguishable from one the
    catalogue never held. This is the only place it appears, and it is the operator's working list:
    price these, or nobody can use them.

    Prices are strings, not numbers, because they are exact decimals to six places and JSON has one
    number type. Requires staff + `plans.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminAiModelPrices | Error
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdminAiModelPrices | Error]:
    """What every AI model we can offer costs, and how old that figure is (staff).

     The platform's **one** AI model price table, in USD per million tokens, with the date each figure
    was read from the vendor and which ranked source answered — an operator's own figure, the nightly
    vendor refresh, the shipped table, or a dated snapshot inheriting its alias's price.

    `unpriced` is the field that makes this screen worth opening. Every customer-facing surface
    **withholds** a model it cannot price — the owner's ruling of 2026-09-09, *"it can never say
    unknown"* — and a withheld model is invisible from the outside, indistinguishable from one the
    catalogue never held. This is the only place it appears, and it is the operator's working list:
    price these, or nobody can use them.

    Prices are strings, not numbers, because they are exact decimals to six places and JSON has one
    number type. Requires staff + `plans.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminAiModelPrices | Error]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> AdminAiModelPrices | Error | None:
    """What every AI model we can offer costs, and how old that figure is (staff).

     The platform's **one** AI model price table, in USD per million tokens, with the date each figure
    was read from the vendor and which ranked source answered — an operator's own figure, the nightly
    vendor refresh, the shipped table, or a dated snapshot inheriting its alias's price.

    `unpriced` is the field that makes this screen worth opening. Every customer-facing surface
    **withholds** a model it cannot price — the owner's ruling of 2026-09-09, *"it can never say
    unknown"* — and a withheld model is invisible from the outside, indistinguishable from one the
    catalogue never held. This is the only place it appears, and it is the operator's working list:
    price these, or nobody can use them.

    Prices are strings, not numbers, because they are exact decimals to six places and JSON has one
    number type. Requires staff + `plans.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminAiModelPrices | Error
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
