from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.post_placement import PostPlacement
from ...types import Response


def _get_kwargs(
    placement_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/v1/content/placements/{placement_id}".format(
            placement_id=quote(str(placement_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | PostPlacement | None:
    if response.status_code == 200:
        response_200 = PostPlacement.from_dict(response.json())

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

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | PostPlacement]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    placement_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | PostPlacement]:
    """Cancel a scheduled publication.

     Refused with 422 once the post is `published` — cancelling a schedule does not take a live page
    down, and answering 200 would leave the customer believing it had. Gated on `links.edit`.

    Args:
        placement_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PostPlacement]
    """

    kwargs = _get_kwargs(
        placement_id=placement_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    placement_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | PostPlacement | None:
    """Cancel a scheduled publication.

     Refused with 422 once the post is `published` — cancelling a schedule does not take a live page
    down, and answering 200 would leave the customer believing it had. Gated on `links.edit`.

    Args:
        placement_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PostPlacement
    """

    return sync_detailed(
        placement_id=placement_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    placement_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | PostPlacement]:
    """Cancel a scheduled publication.

     Refused with 422 once the post is `published` — cancelling a schedule does not take a live page
    down, and answering 200 would leave the customer believing it had. Gated on `links.edit`.

    Args:
        placement_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PostPlacement]
    """

    kwargs = _get_kwargs(
        placement_id=placement_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    placement_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | PostPlacement | None:
    """Cancel a scheduled publication.

     Refused with 422 once the post is `published` — cancelling a schedule does not take a live page
    down, and answering 200 would leave the customer believing it had. Gated on `links.edit`.

    Args:
        placement_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PostPlacement
    """

    return (
        await asyncio_detailed(
            placement_id=placement_id,
            client=client,
        )
    ).parsed
