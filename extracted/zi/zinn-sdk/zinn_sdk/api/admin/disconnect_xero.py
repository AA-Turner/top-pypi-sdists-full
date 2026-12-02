from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.disconnect_xero_response_200 import DisconnectXeroResponse200
from ...models.error import Error
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/v1/admin/accounting/xero/connection",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> DisconnectXeroResponse200 | Error | None:
    if response.status_code == 200:
        response_200 = DisconnectXeroResponse200.from_dict(response.json())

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
) -> Response[DisconnectXeroResponse200 | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[DisconnectXeroResponse200 | Error]:
    """Forget the stored Xero credential (staff).

     Deletes the refresh token from Vault and marks the connection disconnected. ⛔ Does not touch
    anything already posted to Xero — those are the company's books, not ours to withdraw.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DisconnectXeroResponse200 | Error]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> DisconnectXeroResponse200 | Error | None:
    """Forget the stored Xero credential (staff).

     Deletes the refresh token from Vault and marks the connection disconnected. ⛔ Does not touch
    anything already posted to Xero — those are the company's books, not ours to withdraw.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DisconnectXeroResponse200 | Error
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[DisconnectXeroResponse200 | Error]:
    """Forget the stored Xero credential (staff).

     Deletes the refresh token from Vault and marks the connection disconnected. ⛔ Does not touch
    anything already posted to Xero — those are the company's books, not ours to withdraw.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DisconnectXeroResponse200 | Error]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> DisconnectXeroResponse200 | Error | None:
    """Forget the stored Xero credential (staff).

     Deletes the refresh token from Vault and marks the connection disconnected. ⛔ Does not touch
    anything already posted to Xero — those are the company's books, not ours to withdraw.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DisconnectXeroResponse200 | Error
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
