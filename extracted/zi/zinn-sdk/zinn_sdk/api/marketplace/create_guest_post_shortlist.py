from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.create_guest_post_shortlist_body import CreateGuestPostShortlistBody
from ...models.error import Error
from ...models.guest_post_shortlist import GuestPostShortlist
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: CreateGuestPostShortlistBody | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/marketplace/guest-post-shortlists",
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GuestPostShortlist | None:
    if response.status_code == 201:
        response_201 = GuestPostShortlist.from_dict(response.json())

        return response_201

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
) -> Response[Error | GuestPostShortlist]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: CreateGuestPostShortlistBody | Unset = UNSET,
) -> Response[Error | GuestPostShortlist]:
    """Start a guest-post shortlist.

     ANS-132 slice 3. A blank name becomes "My shortlist"; names are cut at 80 characters.

    Args:
        body (CreateGuestPostShortlistBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GuestPostShortlist]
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
    body: CreateGuestPostShortlistBody | Unset = UNSET,
) -> Error | GuestPostShortlist | None:
    """Start a guest-post shortlist.

     ANS-132 slice 3. A blank name becomes "My shortlist"; names are cut at 80 characters.

    Args:
        body (CreateGuestPostShortlistBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GuestPostShortlist
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: CreateGuestPostShortlistBody | Unset = UNSET,
) -> Response[Error | GuestPostShortlist]:
    """Start a guest-post shortlist.

     ANS-132 slice 3. A blank name becomes "My shortlist"; names are cut at 80 characters.

    Args:
        body (CreateGuestPostShortlistBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GuestPostShortlist]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: CreateGuestPostShortlistBody | Unset = UNSET,
) -> Error | GuestPostShortlist | None:
    """Start a guest-post shortlist.

     ANS-132 slice 3. A blank name becomes "My shortlist"; names are cut at 80 characters.

    Args:
        body (CreateGuestPostShortlistBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GuestPostShortlist
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
