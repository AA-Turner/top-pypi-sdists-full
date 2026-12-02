from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.xero_refresh_result import XeroRefreshResult
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/accounting/xero/refresh",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | XeroRefreshResult | None:
    if response.status_code == 200:
        response_200 = XeroRefreshResult.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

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
) -> Response[Error | XeroRefreshResult]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | XeroRefreshResult]:
    """Rotate the Xero token now and report (staff).

     ⛔ Not decoration. Xero's refresh token dies after 60 idle days and Xero **rotates** it on every use,
    so this is what turns *"is Xero still connected?"* from a question nobody can answer into one
    command. The absence of errors is not health.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | XeroRefreshResult]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | XeroRefreshResult | None:
    """Rotate the Xero token now and report (staff).

     ⛔ Not decoration. Xero's refresh token dies after 60 idle days and Xero **rotates** it on every use,
    so this is what turns *"is Xero still connected?"* from a question nobody can answer into one
    command. The absence of errors is not health.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | XeroRefreshResult
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | XeroRefreshResult]:
    """Rotate the Xero token now and report (staff).

     ⛔ Not decoration. Xero's refresh token dies after 60 idle days and Xero **rotates** it on every use,
    so this is what turns *"is Xero still connected?"* from a question nobody can answer into one
    command. The absence of errors is not health.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | XeroRefreshResult]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | XeroRefreshResult | None:
    """Rotate the Xero token now and report (staff).

     ⛔ Not decoration. Xero's refresh token dies after 60 idle days and Xero **rotates** it on every use,
    so this is what turns *"is Xero still connected?"* from a question nobody can answer into one
    command. The absence of errors is not health.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | XeroRefreshResult
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
