from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    token: str,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/public/ads/views/u/{token}".format(
            token=quote(str(token), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | str | None:
    if response.status_code == 200:
        response_200 = response.text
        return response_200

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | str]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    token: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | str]:
    """The saved-view unsubscribe link opened in a browser - a confirm page whose button POSTs; GET itself
    changes nothing (za-286).

     Never unsubscribes: a mail scanner or link previewer fetching the link must not remove anyone.
    Renders a small page in the visitor's language (right to left where it reads so) with one button
    that POSTs `confirm=1` back to this URL. The same page whatever the token (no oracle); `Cache-
    Control: no-store`, `noindex`, `Referrer-Policy: no-referrer`.

    Args:
        token (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | str]
    """

    kwargs = _get_kwargs(
        token=token,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    token: str,
    *,
    client: AuthenticatedClient | Client,
) -> Error | str | None:
    """The saved-view unsubscribe link opened in a browser - a confirm page whose button POSTs; GET itself
    changes nothing (za-286).

     Never unsubscribes: a mail scanner or link previewer fetching the link must not remove anyone.
    Renders a small page in the visitor's language (right to left where it reads so) with one button
    that POSTs `confirm=1` back to this URL. The same page whatever the token (no oracle); `Cache-
    Control: no-store`, `noindex`, `Referrer-Policy: no-referrer`.

    Args:
        token (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | str
    """

    return sync_detailed(
        token=token,
        client=client,
    ).parsed


async def asyncio_detailed(
    token: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | str]:
    """The saved-view unsubscribe link opened in a browser - a confirm page whose button POSTs; GET itself
    changes nothing (za-286).

     Never unsubscribes: a mail scanner or link previewer fetching the link must not remove anyone.
    Renders a small page in the visitor's language (right to left where it reads so) with one button
    that POSTs `confirm=1` back to this URL. The same page whatever the token (no oracle); `Cache-
    Control: no-store`, `noindex`, `Referrer-Policy: no-referrer`.

    Args:
        token (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | str]
    """

    kwargs = _get_kwargs(
        token=token,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    token: str,
    *,
    client: AuthenticatedClient | Client,
) -> Error | str | None:
    """The saved-view unsubscribe link opened in a browser - a confirm page whose button POSTs; GET itself
    changes nothing (za-286).

     Never unsubscribes: a mail scanner or link previewer fetching the link must not remove anyone.
    Renders a small page in the visitor's language (right to left where it reads so) with one button
    that POSTs `confirm=1` back to this URL. The same page whatever the token (no oracle); `Cache-
    Control: no-store`, `noindex`, `Referrer-Policy: no-referrer`.

    Args:
        token (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | str
    """

    return (
        await asyncio_detailed(
            token=token,
            client=client,
        )
    ).parsed
