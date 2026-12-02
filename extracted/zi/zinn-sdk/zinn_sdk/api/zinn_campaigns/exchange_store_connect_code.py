from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.exchange_store_connect_code_body import ExchangeStoreConnectCodeBody
from ...models.exchange_store_connect_code_response_201 import ExchangeStoreConnectCodeResponse201
from ...types import Response


def _get_kwargs(
    *,
    body: ExchangeStoreConnectCodeBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/store-connect/token",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ExchangeStoreConnectCodeResponse201 | None:
    if response.status_code == 201:
        response_201 = ExchangeStoreConnectCodeResponse201.from_dict(response.json())

        return response_201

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
) -> Response[Error | ExchangeStoreConnectCodeResponse201]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ExchangeStoreConnectCodeBody,
) -> Response[Error | ExchangeStoreConnectCodeResponse201]:
    """The store plugin exchanges the one-time code and its PKCE verifier for a store token.

     ⛔ **No session**: server to server from the store. The code is claimed with one conditional write
    before anything else is checked, so it works once; a wrong verifier or another site burns it.
    Unknown, used, expired and mismatched codes are one answer (422 `codeInvalid`). Re-connecting a
    store retires its old token in the same step. The `token` (`zou_…`) is returned ONCE; we keep its
    SHA-256. Audit action `store_connect.connected`.

    Args:
        body (ExchangeStoreConnectCodeBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ExchangeStoreConnectCodeResponse201]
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
    body: ExchangeStoreConnectCodeBody,
) -> Error | ExchangeStoreConnectCodeResponse201 | None:
    """The store plugin exchanges the one-time code and its PKCE verifier for a store token.

     ⛔ **No session**: server to server from the store. The code is claimed with one conditional write
    before anything else is checked, so it works once; a wrong verifier or another site burns it.
    Unknown, used, expired and mismatched codes are one answer (422 `codeInvalid`). Re-connecting a
    store retires its old token in the same step. The `token` (`zou_…`) is returned ONCE; we keep its
    SHA-256. Audit action `store_connect.connected`.

    Args:
        body (ExchangeStoreConnectCodeBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ExchangeStoreConnectCodeResponse201
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ExchangeStoreConnectCodeBody,
) -> Response[Error | ExchangeStoreConnectCodeResponse201]:
    """The store plugin exchanges the one-time code and its PKCE verifier for a store token.

     ⛔ **No session**: server to server from the store. The code is claimed with one conditional write
    before anything else is checked, so it works once; a wrong verifier or another site burns it.
    Unknown, used, expired and mismatched codes are one answer (422 `codeInvalid`). Re-connecting a
    store retires its old token in the same step. The `token` (`zou_…`) is returned ONCE; we keep its
    SHA-256. Audit action `store_connect.connected`.

    Args:
        body (ExchangeStoreConnectCodeBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ExchangeStoreConnectCodeResponse201]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: ExchangeStoreConnectCodeBody,
) -> Error | ExchangeStoreConnectCodeResponse201 | None:
    """The store plugin exchanges the one-time code and its PKCE verifier for a store token.

     ⛔ **No session**: server to server from the store. The code is claimed with one conditional write
    before anything else is checked, so it works once; a wrong verifier or another site burns it.
    Unknown, used, expired and mismatched codes are one answer (422 `codeInvalid`). Re-connecting a
    store retires its old token in the same step. The `token` (`zou_…`) is returned ONCE; we keep its
    SHA-256. Audit action `store_connect.connected`.

    Args:
        body (ExchangeStoreConnectCodeBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ExchangeStoreConnectCodeResponse201
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
