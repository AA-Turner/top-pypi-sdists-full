from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...types import UNSET, Response


def _get_kwargs(
    link_id: UUID,
    item_id: UUID,
    *,
    confirm: str,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["confirm"] = confirm

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/v1/board-github/links/{link_id}/items/{item_id}".format(
            link_id=quote(str(link_id), safe=""),
            item_id=quote(str(item_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Any | Error | None:
    if response.status_code == 204:
        response_204 = cast(Any, None)
        return response_204

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Any | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    link_id: UUID,
    item_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    confirm: str,
) -> Response[Any | Error]:
    """Remove an item from the GitHub Project, permanently.

     **There is no undo, on either side.** For a draft item GitHub destroys the content outright; for an
    issue or a pull request the item leaves the project and the issue itself survives. A customer cannot
    be expected to know which of those they are about to do, so the screen says it and this endpoint
    refuses without an explicit confirmation.

    `confirm` must equal the item's own GitHub node id (`item_node_id`), not a boolean and not the word
    "delete". A boolean confirms *that you meant to delete something*; the node id confirms *which one*,
    so a stale tab, a re-sorted board or a double submit that lands on a neighbouring row is refused
    rather than granted.

    Archiving is the reversible alternative and is usually what a person clearing a Done column actually
    wants — see the `archive` sub-resource.

    Args:
        link_id (UUID):
        item_id (UUID):
        confirm (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
    """

    kwargs = _get_kwargs(
        link_id=link_id,
        item_id=item_id,
        confirm=confirm,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    link_id: UUID,
    item_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    confirm: str,
) -> Any | Error | None:
    """Remove an item from the GitHub Project, permanently.

     **There is no undo, on either side.** For a draft item GitHub destroys the content outright; for an
    issue or a pull request the item leaves the project and the issue itself survives. A customer cannot
    be expected to know which of those they are about to do, so the screen says it and this endpoint
    refuses without an explicit confirmation.

    `confirm` must equal the item's own GitHub node id (`item_node_id`), not a boolean and not the word
    "delete". A boolean confirms *that you meant to delete something*; the node id confirms *which one*,
    so a stale tab, a re-sorted board or a double submit that lands on a neighbouring row is refused
    rather than granted.

    Archiving is the reversible alternative and is usually what a person clearing a Done column actually
    wants — see the `archive` sub-resource.

    Args:
        link_id (UUID):
        item_id (UUID):
        confirm (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return sync_detailed(
        link_id=link_id,
        item_id=item_id,
        client=client,
        confirm=confirm,
    ).parsed


async def asyncio_detailed(
    link_id: UUID,
    item_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    confirm: str,
) -> Response[Any | Error]:
    """Remove an item from the GitHub Project, permanently.

     **There is no undo, on either side.** For a draft item GitHub destroys the content outright; for an
    issue or a pull request the item leaves the project and the issue itself survives. A customer cannot
    be expected to know which of those they are about to do, so the screen says it and this endpoint
    refuses without an explicit confirmation.

    `confirm` must equal the item's own GitHub node id (`item_node_id`), not a boolean and not the word
    "delete". A boolean confirms *that you meant to delete something*; the node id confirms *which one*,
    so a stale tab, a re-sorted board or a double submit that lands on a neighbouring row is refused
    rather than granted.

    Archiving is the reversible alternative and is usually what a person clearing a Done column actually
    wants — see the `archive` sub-resource.

    Args:
        link_id (UUID):
        item_id (UUID):
        confirm (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
    """

    kwargs = _get_kwargs(
        link_id=link_id,
        item_id=item_id,
        confirm=confirm,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    link_id: UUID,
    item_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    confirm: str,
) -> Any | Error | None:
    """Remove an item from the GitHub Project, permanently.

     **There is no undo, on either side.** For a draft item GitHub destroys the content outright; for an
    issue or a pull request the item leaves the project and the issue itself survives. A customer cannot
    be expected to know which of those they are about to do, so the screen says it and this endpoint
    refuses without an explicit confirmation.

    `confirm` must equal the item's own GitHub node id (`item_node_id`), not a boolean and not the word
    "delete". A boolean confirms *that you meant to delete something*; the node id confirms *which one*,
    so a stale tab, a re-sorted board or a double submit that lands on a neighbouring row is refused
    rather than granted.

    Archiving is the reversible alternative and is usually what a person clearing a Done column actually
    wants — see the `archive` sub-resource.

    Args:
        link_id (UUID):
        item_id (UUID):
        confirm (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return (
        await asyncio_detailed(
            link_id=link_id,
            item_id=item_id,
            client=client,
            confirm=confirm,
        )
    ).parsed
