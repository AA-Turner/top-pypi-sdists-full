from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.guest_post_shortlist import GuestPostShortlist
from ...types import Response


def _get_kwargs(
    shortlist_id: str,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/marketplace/guest-post-shortlists/{shortlist_id}/share".format(
            shortlist_id=quote(str(shortlist_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GuestPostShortlist | None:
    if response.status_code == 200:
        response_200 = GuestPostShortlist.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | GuestPostShortlist]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    shortlist_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | GuestPostShortlist]:
    """Start (or keep) the share link of a shortlist.

     ANS-132 slice 3. Returns `share_token`; the link is `<dashboard>/guest-post-
    sites/shortlist/<token>`. Idempotent: the same token until the share is stopped.

    Args:
        shortlist_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GuestPostShortlist]
    """

    kwargs = _get_kwargs(
        shortlist_id=shortlist_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    shortlist_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Error | GuestPostShortlist | None:
    """Start (or keep) the share link of a shortlist.

     ANS-132 slice 3. Returns `share_token`; the link is `<dashboard>/guest-post-
    sites/shortlist/<token>`. Idempotent: the same token until the share is stopped.

    Args:
        shortlist_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GuestPostShortlist
    """

    return sync_detailed(
        shortlist_id=shortlist_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    shortlist_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | GuestPostShortlist]:
    """Start (or keep) the share link of a shortlist.

     ANS-132 slice 3. Returns `share_token`; the link is `<dashboard>/guest-post-
    sites/shortlist/<token>`. Idempotent: the same token until the share is stopped.

    Args:
        shortlist_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GuestPostShortlist]
    """

    kwargs = _get_kwargs(
        shortlist_id=shortlist_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    shortlist_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Error | GuestPostShortlist | None:
    """Start (or keep) the share link of a shortlist.

     ANS-132 slice 3. Returns `share_token`; the link is `<dashboard>/guest-post-
    sites/shortlist/<token>`. Idempotent: the same token until the share is stopped.

    Args:
        shortlist_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GuestPostShortlist
    """

    return (
        await asyncio_detailed(
            shortlist_id=shortlist_id,
            client=client,
        )
    ).parsed
