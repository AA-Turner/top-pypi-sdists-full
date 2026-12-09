from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_guest_post_shortlists_response_200 import ListGuestPostShortlistsResponse200
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/marketplace/guest-post-shortlists",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListGuestPostShortlistsResponse200 | None:
    if response.status_code == 200:
        response_200 = ListGuestPostShortlistsResponse200.from_dict(response.json())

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
) -> Response[Error | ListGuestPostShortlistsResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListGuestPostShortlistsResponse200]:
    """This organisation's saved guest-post shortlists.

     ANS-132 slice 3. Requires `billing.payment.manage` (the permission that orders a post). A shortlist
    holds site ids only, never a domain. `Cache-Control: private, no-store`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListGuestPostShortlistsResponse200]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | ListGuestPostShortlistsResponse200 | None:
    """This organisation's saved guest-post shortlists.

     ANS-132 slice 3. Requires `billing.payment.manage` (the permission that orders a post). A shortlist
    holds site ids only, never a domain. `Cache-Control: private, no-store`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListGuestPostShortlistsResponse200
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListGuestPostShortlistsResponse200]:
    """This organisation's saved guest-post shortlists.

     ANS-132 slice 3. Requires `billing.payment.manage` (the permission that orders a post). A shortlist
    holds site ids only, never a domain. `Cache-Control: private, no-store`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListGuestPostShortlistsResponse200]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | ListGuestPostShortlistsResponse200 | None:
    """This organisation's saved guest-post shortlists.

     ANS-132 slice 3. Requires `billing.payment.manage` (the permission that orders a post). A shortlist
    holds site ids only, never a domain. `Cache-Control: private, no-store`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListGuestPostShortlistsResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
