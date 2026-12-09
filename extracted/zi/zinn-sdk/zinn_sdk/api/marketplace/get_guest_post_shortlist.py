from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.guest_post_shortlist_page import GuestPostShortlistPage
from ...types import UNSET, Response, Unset


def _get_kwargs(
    shortlist_id: str,
    *,
    page: int | Unset = 1,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["page"] = page

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/marketplace/guest-post-shortlists/{shortlist_id}".format(
            shortlist_id=quote(str(shortlist_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GuestPostShortlistPage | None:
    if response.status_code == 200:
        response_200 = GuestPostShortlistPage.from_dict(response.json())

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
) -> Response[Error | GuestPostShortlistPage]:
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
    page: int | Unset = 1,
) -> Response[Error | GuestPostShortlistPage]:
    """One shortlist with its sites (real domains, signed in), one page at a time.

     ANS-132 slice 3. A site that has since been held or withdrawn is left out and counted in
    `unavailable`. Another organisation's shortlist is 404.

    Args:
        shortlist_id (str):
        page (int | Unset):  Default: 1.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GuestPostShortlistPage]
    """

    kwargs = _get_kwargs(
        shortlist_id=shortlist_id,
        page=page,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    shortlist_id: str,
    *,
    client: AuthenticatedClient | Client,
    page: int | Unset = 1,
) -> Error | GuestPostShortlistPage | None:
    """One shortlist with its sites (real domains, signed in), one page at a time.

     ANS-132 slice 3. A site that has since been held or withdrawn is left out and counted in
    `unavailable`. Another organisation's shortlist is 404.

    Args:
        shortlist_id (str):
        page (int | Unset):  Default: 1.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GuestPostShortlistPage
    """

    return sync_detailed(
        shortlist_id=shortlist_id,
        client=client,
        page=page,
    ).parsed


async def asyncio_detailed(
    shortlist_id: str,
    *,
    client: AuthenticatedClient | Client,
    page: int | Unset = 1,
) -> Response[Error | GuestPostShortlistPage]:
    """One shortlist with its sites (real domains, signed in), one page at a time.

     ANS-132 slice 3. A site that has since been held or withdrawn is left out and counted in
    `unavailable`. Another organisation's shortlist is 404.

    Args:
        shortlist_id (str):
        page (int | Unset):  Default: 1.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GuestPostShortlistPage]
    """

    kwargs = _get_kwargs(
        shortlist_id=shortlist_id,
        page=page,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    shortlist_id: str,
    *,
    client: AuthenticatedClient | Client,
    page: int | Unset = 1,
) -> Error | GuestPostShortlistPage | None:
    """One shortlist with its sites (real domains, signed in), one page at a time.

     ANS-132 slice 3. A site that has since been held or withdrawn is left out and counted in
    `unavailable`. Another organisation's shortlist is 404.

    Args:
        shortlist_id (str):
        page (int | Unset):  Default: 1.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GuestPostShortlistPage
    """

    return (
        await asyncio_detailed(
            shortlist_id=shortlist_id,
            client=client,
            page=page,
        )
    ).parsed
