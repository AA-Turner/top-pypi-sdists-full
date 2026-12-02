from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.shared_board_expired import SharedBoardExpired
from ...models.shared_board_joined import SharedBoardJoined
from ...types import Response


def _get_kwargs(
    share_token: str,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/public/boards/shared/{share_token}/join".format(
            share_token=quote(str(share_token), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SharedBoardExpired | SharedBoardJoined | None:
    if response.status_code == 200:
        response_200 = SharedBoardJoined.from_dict(response.json())

        return response_200

    if response.status_code == 201:
        response_201 = SharedBoardJoined.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 410:
        response_410 = SharedBoardExpired.from_dict(response.json())

        return response_410

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SharedBoardExpired | SharedBoardJoined]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    share_token: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SharedBoardExpired | SharedBoardJoined]:
    """Take the seat a share link grants you.

     Requires a signed-in person — this is the *"one screen from the invite, with the board waiting on
    the other side"* half of the flow. A `viewer` link needs no join and says so rather than refusing,
    because a UI offering **Join** on a read-only link is a UI bug and the honest answer costs one
    field.

    Idempotent: somebody already on the board gets their existing seat back and it does **not** consume
    one of the link's uses. A client who bookmarks the link and opens it every Monday must not exhaust a
    5-use link by themselves.

    Args:
        share_token (str):  Example: zbi_hV3n2QpR8sT1uV4wX7yZ0aB3cD6eF9gH2iJ5kL8mN1o.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SharedBoardExpired | SharedBoardJoined]
    """

    kwargs = _get_kwargs(
        share_token=share_token,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    share_token: str,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SharedBoardExpired | SharedBoardJoined | None:
    """Take the seat a share link grants you.

     Requires a signed-in person — this is the *"one screen from the invite, with the board waiting on
    the other side"* half of the flow. A `viewer` link needs no join and says so rather than refusing,
    because a UI offering **Join** on a read-only link is a UI bug and the honest answer costs one
    field.

    Idempotent: somebody already on the board gets their existing seat back and it does **not** consume
    one of the link's uses. A client who bookmarks the link and opens it every Monday must not exhaust a
    5-use link by themselves.

    Args:
        share_token (str):  Example: zbi_hV3n2QpR8sT1uV4wX7yZ0aB3cD6eF9gH2iJ5kL8mN1o.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SharedBoardExpired | SharedBoardJoined
    """

    return sync_detailed(
        share_token=share_token,
        client=client,
    ).parsed


async def asyncio_detailed(
    share_token: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SharedBoardExpired | SharedBoardJoined]:
    """Take the seat a share link grants you.

     Requires a signed-in person — this is the *"one screen from the invite, with the board waiting on
    the other side"* half of the flow. A `viewer` link needs no join and says so rather than refusing,
    because a UI offering **Join** on a read-only link is a UI bug and the honest answer costs one
    field.

    Idempotent: somebody already on the board gets their existing seat back and it does **not** consume
    one of the link's uses. A client who bookmarks the link and opens it every Monday must not exhaust a
    5-use link by themselves.

    Args:
        share_token (str):  Example: zbi_hV3n2QpR8sT1uV4wX7yZ0aB3cD6eF9gH2iJ5kL8mN1o.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SharedBoardExpired | SharedBoardJoined]
    """

    kwargs = _get_kwargs(
        share_token=share_token,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    share_token: str,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SharedBoardExpired | SharedBoardJoined | None:
    """Take the seat a share link grants you.

     Requires a signed-in person — this is the *"one screen from the invite, with the board waiting on
    the other side"* half of the flow. A `viewer` link needs no join and says so rather than refusing,
    because a UI offering **Join** on a read-only link is a UI bug and the honest answer costs one
    field.

    Idempotent: somebody already on the board gets their existing seat back and it does **not** consume
    one of the link's uses. A client who bookmarks the link and opens it every Monday must not exhaust a
    5-use link by themselves.

    Args:
        share_token (str):  Example: zbi_hV3n2QpR8sT1uV4wX7yZ0aB3cD6eF9gH2iJ5kL8mN1o.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SharedBoardExpired | SharedBoardJoined
    """

    return (
        await asyncio_detailed(
            share_token=share_token,
            client=client,
        )
    ).parsed
