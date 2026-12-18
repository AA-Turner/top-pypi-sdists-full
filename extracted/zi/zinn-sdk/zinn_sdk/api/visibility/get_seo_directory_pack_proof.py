from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    pack_id: UUID,
    submission_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/seo-autopilot/directory-packs/{pack_id}/proof/{submission_id}".format(
            pack_id=quote(str(pack_id), safe=""),
            submission_id=quote(str(submission_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | None:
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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    pack_id: UUID,
    submission_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error]:
    """The confirmation-page picture of one directory submission (JPEG).

     Taken by the robot the moment a directory confirmed the submission (the password field blurred).
    Private to the pack's org: any other pack or submission is a 404. Served `private, no-store`.

    Args:
        pack_id (UUID):
        submission_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error]
    """

    kwargs = _get_kwargs(
        pack_id=pack_id,
        submission_id=submission_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    pack_id: UUID,
    submission_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | None:
    """The confirmation-page picture of one directory submission (JPEG).

     Taken by the robot the moment a directory confirmed the submission (the password field blurred).
    Private to the pack's org: any other pack or submission is a 404. Served `private, no-store`.

    Args:
        pack_id (UUID):
        submission_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error
    """

    return sync_detailed(
        pack_id=pack_id,
        submission_id=submission_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    pack_id: UUID,
    submission_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error]:
    """The confirmation-page picture of one directory submission (JPEG).

     Taken by the robot the moment a directory confirmed the submission (the password field blurred).
    Private to the pack's org: any other pack or submission is a 404. Served `private, no-store`.

    Args:
        pack_id (UUID):
        submission_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error]
    """

    kwargs = _get_kwargs(
        pack_id=pack_id,
        submission_id=submission_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    pack_id: UUID,
    submission_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | None:
    """The confirmation-page picture of one directory submission (JPEG).

     Taken by the robot the moment a directory confirmed the submission (the password field blurred).
    Private to the pack's org: any other pack or submission is a 404. Served `private, no-store`.

    Args:
        pack_id (UUID):
        submission_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error
    """

    return (
        await asyncio_detailed(
            pack_id=pack_id,
            submission_id=submission_id,
            client=client,
        )
    ).parsed
