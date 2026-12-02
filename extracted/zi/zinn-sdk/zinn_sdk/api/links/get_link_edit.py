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
        "method": "get",
        "url": "/v1/link-edits/{edit_id}".format(
            edit_id=quote(str(edit_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | LinkEdit | None:
    if response.status_code == 200:
        response_200 = LinkEdit.from_dict(response.json())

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
    """One bulk edit, and what happened on every site.

     Poll this while `status` is `pending` or `running`. Each entry in `items` is one site, and it
    carries the exact strings that were replaced — an edit screen that reports "197 links changed" and
    cannot show you one of them is asking to be trusted rather than checked.

    Gated on `links.view`: reading what was done is reading.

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
    """One bulk edit, and what happened on every site.

     Poll this while `status` is `pending` or `running`. Each entry in `items` is one site, and it
    carries the exact strings that were replaced — an edit screen that reports "197 links changed" and
    cannot show you one of them is asking to be trusted rather than checked.

    Gated on `links.view`: reading what was done is reading.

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
    """One bulk edit, and what happened on every site.

     Poll this while `status` is `pending` or `running`. Each entry in `items` is one site, and it
    carries the exact strings that were replaced — an edit screen that reports "197 links changed" and
    cannot show you one of them is asking to be trusted rather than checked.

    Gated on `links.view`: reading what was done is reading.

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
    """One bulk edit, and what happened on every site.

     Poll this while `status` is `pending` or `running`. Each entry in `items` is one site, and it
    carries the exact strings that were replaced — an edit screen that reports "197 links changed" and
    cannot show you one of them is asking to be trusted rather than checked.

    Gated on `links.view`: reading what was done is reading.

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
