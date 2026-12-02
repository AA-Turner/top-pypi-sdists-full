from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.link_set import LinkSet
from ...models.link_set_write import LinkSetWrite
from ...types import Response


def _get_kwargs(
    link_set_id: UUID,
    *,
    body: LinkSetWrite,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/content/link-sets/{link_set_id}".format(
            link_set_id=quote(str(link_set_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | LinkSet | None:
    if response.status_code == 200:
        response_200 = LinkSet.from_dict(response.json())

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

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | LinkSet]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    link_set_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: LinkSetWrite,
) -> Response[Error | LinkSet]:
    """Rename a link set, archive it, or replace its links.

     Gated on `links.edit`. Sending `entries` replaces the whole list. That is safe for a link's
    placement history because the history is keyed on the URL and wording, not on a row id — so editing
    the list does not reset how often a link has been used.

    Args:
        link_set_id (UUID):
        body (LinkSetWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | LinkSet]
    """

    kwargs = _get_kwargs(
        link_set_id=link_set_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    link_set_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: LinkSetWrite,
) -> Error | LinkSet | None:
    """Rename a link set, archive it, or replace its links.

     Gated on `links.edit`. Sending `entries` replaces the whole list. That is safe for a link's
    placement history because the history is keyed on the URL and wording, not on a row id — so editing
    the list does not reset how often a link has been used.

    Args:
        link_set_id (UUID):
        body (LinkSetWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | LinkSet
    """

    return sync_detailed(
        link_set_id=link_set_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    link_set_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: LinkSetWrite,
) -> Response[Error | LinkSet]:
    """Rename a link set, archive it, or replace its links.

     Gated on `links.edit`. Sending `entries` replaces the whole list. That is safe for a link's
    placement history because the history is keyed on the URL and wording, not on a row id — so editing
    the list does not reset how often a link has been used.

    Args:
        link_set_id (UUID):
        body (LinkSetWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | LinkSet]
    """

    kwargs = _get_kwargs(
        link_set_id=link_set_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    link_set_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: LinkSetWrite,
) -> Error | LinkSet | None:
    """Rename a link set, archive it, or replace its links.

     Gated on `links.edit`. Sending `entries` replaces the whole list. That is safe for a link's
    placement history because the history is keyed on the URL and wording, not on a row id — so editing
    the list does not reset how often a link has been used.

    Args:
        link_set_id (UUID):
        body (LinkSetWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | LinkSet
    """

    return (
        await asyncio_detailed(
            link_set_id=link_set_id,
            client=client,
            body=body,
        )
    ).parsed
