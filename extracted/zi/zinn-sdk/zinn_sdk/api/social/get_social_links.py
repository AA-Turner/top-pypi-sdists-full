from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.social_link_list import SocialLinkList
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/social/links",
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SocialLinkList | None:
    if response.status_code == 200:
        response_200 = SocialLinkList.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SocialLinkList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SocialLinkList]:
    """The short links Zinn® Social made for published posts (newest first, one page), with clicks per link
    and per network.

     Every link in a published post is replaced by a zinnsocial.com/s/{code} short link carrying UTM tags
    (one per post variant and URL). Each visit through it is counted before the redirect. by_channel and
    total_clicks cover every link of the organisation, not only the page returned.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SocialLinkList]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | SocialLinkList | None:
    """The short links Zinn® Social made for published posts (newest first, one page), with clicks per link
    and per network.

     Every link in a published post is replaced by a zinnsocial.com/s/{code} short link carrying UTM tags
    (one per post variant and URL). Each visit through it is counted before the redirect. by_channel and
    total_clicks cover every link of the organisation, not only the page returned.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SocialLinkList
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SocialLinkList]:
    """The short links Zinn® Social made for published posts (newest first, one page), with clicks per link
    and per network.

     Every link in a published post is replaced by a zinnsocial.com/s/{code} short link carrying UTM tags
    (one per post variant and URL). Each visit through it is counted before the redirect. by_channel and
    total_clicks cover every link of the organisation, not only the page returned.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SocialLinkList]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | SocialLinkList | None:
    """The short links Zinn® Social made for published posts (newest first, one page), with clicks per link
    and per network.

     Every link in a published post is replaced by a zinnsocial.com/s/{code} short link carrying UTM tags
    (one per post variant and URL). Each visit through it is counted before the redirect. by_channel and
    total_clicks cover every link of the organisation, not only the page returned.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SocialLinkList
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
