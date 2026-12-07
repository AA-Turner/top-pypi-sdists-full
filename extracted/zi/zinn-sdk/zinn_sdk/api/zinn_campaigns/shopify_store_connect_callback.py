from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    shop: str,
    code: str,
    state: str,
    hmac: str,
    timestamp: str | Unset = UNSET,
    host: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["shop"] = shop

    params["code"] = code

    params["state"] = state

    params["hmac"] = hmac

    params["timestamp"] = timestamp

    params["host"] = host

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/store-connect/shopify/callback",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Any | None:
    if response.status_code == 302:
        return None

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Any]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    shop: str,
    code: str,
    state: str,
    hmac: str,
    timestamp: str | Unset = UNSET,
    host: str | Unset = UNSET,
) -> Response[Any]:
    """Shopify's OAuth redirect after the merchant approves the Zinn® app.

     ⛔ **No session**: the browser arrives from Shopify. The query HMAC (hex SHA-256 under the app
    secret) and the single-use state are checked before the code is exchanged. The offline token goes to
    Vault (`secret/store-connect/<org>/<connection>`), never a row; a shop already connected anywhere is
    replaced, so its webhooks feed exactly one org. The shop is subscribed to `orders/create`,
    `orders/paid`, `checkouts/update`, `customers/create` and `app/uninstalled`. Always answers 302 to
    the dashboard's Campaigns page with `shopify=connected|partial|expired|failed`.

    Args:
        shop (str):
        code (str):
        state (str):
        hmac (str):
        timestamp (str | Unset):
        host (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any]
    """

    kwargs = _get_kwargs(
        shop=shop,
        code=code,
        state=state,
        hmac=hmac,
        timestamp=timestamp,
        host=host,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    shop: str,
    code: str,
    state: str,
    hmac: str,
    timestamp: str | Unset = UNSET,
    host: str | Unset = UNSET,
) -> Response[Any]:
    """Shopify's OAuth redirect after the merchant approves the Zinn® app.

     ⛔ **No session**: the browser arrives from Shopify. The query HMAC (hex SHA-256 under the app
    secret) and the single-use state are checked before the code is exchanged. The offline token goes to
    Vault (`secret/store-connect/<org>/<connection>`), never a row; a shop already connected anywhere is
    replaced, so its webhooks feed exactly one org. The shop is subscribed to `orders/create`,
    `orders/paid`, `checkouts/update`, `customers/create` and `app/uninstalled`. Always answers 302 to
    the dashboard's Campaigns page with `shopify=connected|partial|expired|failed`.

    Args:
        shop (str):
        code (str):
        state (str):
        hmac (str):
        timestamp (str | Unset):
        host (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any]
    """

    kwargs = _get_kwargs(
        shop=shop,
        code=code,
        state=state,
        hmac=hmac,
        timestamp=timestamp,
        host=host,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)
