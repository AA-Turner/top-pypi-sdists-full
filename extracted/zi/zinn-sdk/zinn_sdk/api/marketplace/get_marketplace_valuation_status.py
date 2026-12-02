from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.get_marketplace_valuation_status_response_200 import GetMarketplaceValuationStatusResponse200
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/marketplace/valuation-status",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> GetMarketplaceValuationStatusResponse200 | None:
    if response.status_code == 200:
        response_200 = GetMarketplaceValuationStatusResponse200.from_dict(response.json())

        return response_200

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[GetMarketplaceValuationStatusResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[GetMarketplaceValuationStatusResponse200]:
    """Whether the public valuation estimate is switched on.

     s1014 L69 (docs/1068 Q9). Anonymous. What the storeflips calculator asks before it shows itself; the
    pilot is never disclosed here.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[GetMarketplaceValuationStatusResponse200]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> GetMarketplaceValuationStatusResponse200 | None:
    """Whether the public valuation estimate is switched on.

     s1014 L69 (docs/1068 Q9). Anonymous. What the storeflips calculator asks before it shows itself; the
    pilot is never disclosed here.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        GetMarketplaceValuationStatusResponse200
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[GetMarketplaceValuationStatusResponse200]:
    """Whether the public valuation estimate is switched on.

     s1014 L69 (docs/1068 Q9). Anonymous. What the storeflips calculator asks before it shows itself; the
    pilot is never disclosed here.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[GetMarketplaceValuationStatusResponse200]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> GetMarketplaceValuationStatusResponse200 | None:
    """Whether the public valuation estimate is switched on.

     s1014 L69 (docs/1068 Q9). Anonymous. What the storeflips calculator asks before it shows itself; the
    pilot is never disclosed here.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        GetMarketplaceValuationStatusResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
