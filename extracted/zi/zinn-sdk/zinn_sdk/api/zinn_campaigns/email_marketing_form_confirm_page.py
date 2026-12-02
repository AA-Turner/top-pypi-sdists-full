from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    l: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["l"] = l

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/public/email-marketing/fc",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> str | None:
    if response.status_code == 200:
        response_200 = response.text
        return response_200

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[str]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    l: str | Unset = UNSET,
) -> Response[str]:
    """The double opt-in confirmation page (no login).

     Shows a confirm button. The signed token travels in the URL fragment (`#t=`), so it never reaches a
    server log or a link scanner; only the button's POST confirms.

    Args:
        l (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[str]
    """

    kwargs = _get_kwargs(
        l=l,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    l: str | Unset = UNSET,
) -> str | None:
    """The double opt-in confirmation page (no login).

     Shows a confirm button. The signed token travels in the URL fragment (`#t=`), so it never reaches a
    server log or a link scanner; only the button's POST confirms.

    Args:
        l (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        str
    """

    return sync_detailed(
        client=client,
        l=l,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    l: str | Unset = UNSET,
) -> Response[str]:
    """The double opt-in confirmation page (no login).

     Shows a confirm button. The signed token travels in the URL fragment (`#t=`), so it never reaches a
    server log or a link scanner; only the button's POST confirms.

    Args:
        l (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[str]
    """

    kwargs = _get_kwargs(
        l=l,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    l: str | Unset = UNSET,
) -> str | None:
    """The double opt-in confirmation page (no login).

     Shows a confirm button. The signed token travels in the URL fragment (`#t=`), so it never reaches a
    server log or a link scanner; only the button's POST confirms.

    Args:
        l (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        str
    """

    return (
        await asyncio_detailed(
            client=client,
            l=l,
        )
    ).parsed
