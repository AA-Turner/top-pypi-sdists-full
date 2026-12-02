from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.status_subscribe_result import StatusSubscribeResult
from ...types import UNSET, Response


def _get_kwargs(
    *,
    token: str,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["token"] = token

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/public/status/unsubscribe",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> StatusSubscribeResult | None:
    if response.status_code == 200:
        response_200 = StatusSubscribeResult.from_dict(response.json())

        return response_200

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[StatusSubscribeResult]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    token: str,
) -> Response[StatusSubscribeResult]:
    """Stop receiving status emails.

     The target of the unsubscribe link carried by every status email.

    ⛔ Always **200**, whether or not the token matched. An unsubscribe link clicked twice — or
    prefetched by a mail client — must never show somebody an error about their own withdrawal, and a
    404 would confirm which tokens are real.

    Args:
        token (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[StatusSubscribeResult]
    """

    kwargs = _get_kwargs(
        token=token,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    token: str,
) -> StatusSubscribeResult | None:
    """Stop receiving status emails.

     The target of the unsubscribe link carried by every status email.

    ⛔ Always **200**, whether or not the token matched. An unsubscribe link clicked twice — or
    prefetched by a mail client — must never show somebody an error about their own withdrawal, and a
    404 would confirm which tokens are real.

    Args:
        token (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        StatusSubscribeResult
    """

    return sync_detailed(
        client=client,
        token=token,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    token: str,
) -> Response[StatusSubscribeResult]:
    """Stop receiving status emails.

     The target of the unsubscribe link carried by every status email.

    ⛔ Always **200**, whether or not the token matched. An unsubscribe link clicked twice — or
    prefetched by a mail client — must never show somebody an error about their own withdrawal, and a
    404 would confirm which tokens are real.

    Args:
        token (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[StatusSubscribeResult]
    """

    kwargs = _get_kwargs(
        token=token,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    token: str,
) -> StatusSubscribeResult | None:
    """Stop receiving status emails.

     The target of the unsubscribe link carried by every status email.

    ⛔ Always **200**, whether or not the token matched. An unsubscribe link clicked twice — or
    prefetched by a mail client — must never show somebody an error about their own withdrawal, and a
    404 would confirm which tokens are real.

    Args:
        token (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        StatusSubscribeResult
    """

    return (
        await asyncio_detailed(
            client=client,
            token=token,
        )
    ).parsed
