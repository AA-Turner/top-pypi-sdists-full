from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.link_edit import LinkEdit
from ...types import Response


def _get_kwargs(
    edit_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/link-edits/{edit_id}/undo".format(
            edit_id=quote(str(edit_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | LinkEdit | None:
    if response.status_code == 202:
        response_202 = LinkEdit.from_dict(response.json())

        return response_202

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | LinkEdit]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    edit_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | LinkEdit]:
    """Put back exactly what a bulk edit replaced.

     Reverses the items that actually **applied** — a `stale` item is not reversed, because re-inserting
    a link the customer had already removed themselves would be a change nobody asked for, and a failed
    item never wrote anything to put back.

    Once. A second undo would reverse the first and put the original change back, which is the opposite
    of what the button says, so it is a `409`.

    Args:
        edit_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | LinkEdit]
    """

    kwargs = _get_kwargs(
        edit_id=edit_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    edit_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | LinkEdit | None:
    """Put back exactly what a bulk edit replaced.

     Reverses the items that actually **applied** — a `stale` item is not reversed, because re-inserting
    a link the customer had already removed themselves would be a change nobody asked for, and a failed
    item never wrote anything to put back.

    Once. A second undo would reverse the first and put the original change back, which is the opposite
    of what the button says, so it is a `409`.

    Args:
        edit_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | LinkEdit
    """

    return sync_detailed(
        edit_id=edit_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    edit_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | LinkEdit]:
    """Put back exactly what a bulk edit replaced.

     Reverses the items that actually **applied** — a `stale` item is not reversed, because re-inserting
    a link the customer had already removed themselves would be a change nobody asked for, and a failed
    item never wrote anything to put back.

    Once. A second undo would reverse the first and put the original change back, which is the opposite
    of what the button says, so it is a `409`.

    Args:
        edit_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | LinkEdit]
    """

    kwargs = _get_kwargs(
        edit_id=edit_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    edit_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | LinkEdit | None:
    """Put back exactly what a bulk edit replaced.

     Reverses the items that actually **applied** — a `stale` item is not reversed, because re-inserting
    a link the customer had already removed themselves would be a change nobody asked for, and a failed
    item never wrote anything to put back.

    Once. A second undo would reverse the first and put the original change back, which is the opposite
    of what the button says, so it is a `409`.

    Args:
        edit_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | LinkEdit
    """

    return (
        await asyncio_detailed(
            edit_id=edit_id,
            client=client,
        )
    ).parsed
