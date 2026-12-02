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
    connection_id: UUID,
    review_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/connections/{connection_id}/reviews/{review_id}/undo".format(
            connection_id=quote(str(connection_id), safe=""),
            review_id=quote(str(review_id), safe=""),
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

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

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
    connection_id: UUID,
    review_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error]:
    """Put a review's decision back and open the review again (AUTOREVIEW1).

     Gated on `ads.manage`; audit action `ads.review_undo`. Within 30 days: a pause's changes are undone,
    a revert is applied again as a new change (with its own Undo), an extension gets its old due day
    back (until it is judged again). Otherwise `422 reviewNothingToUndo`.

    Args:
        connection_id (UUID):
        review_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        review_id=review_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    review_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | None:
    """Put a review's decision back and open the review again (AUTOREVIEW1).

     Gated on `ads.manage`; audit action `ads.review_undo`. Within 30 days: a pause's changes are undone,
    a revert is applied again as a new change (with its own Undo), an extension gets its old due day
    back (until it is judged again). Otherwise `422 reviewNothingToUndo`.

    Args:
        connection_id (UUID):
        review_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error
    """

    return sync_detailed(
        connection_id=connection_id,
        review_id=review_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    review_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error]:
    """Put a review's decision back and open the review again (AUTOREVIEW1).

     Gated on `ads.manage`; audit action `ads.review_undo`. Within 30 days: a pause's changes are undone,
    a revert is applied again as a new change (with its own Undo), an extension gets its old due day
    back (until it is judged again). Otherwise `422 reviewNothingToUndo`.

    Args:
        connection_id (UUID):
        review_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        review_id=review_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    review_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | None:
    """Put a review's decision back and open the review again (AUTOREVIEW1).

     Gated on `ads.manage`; audit action `ads.review_undo`. Within 30 days: a pause's changes are undone,
    a revert is applied again as a new change (with its own Undo), an extension gets its old due day
    back (until it is judged again). Otherwise `422 reviewNothingToUndo`.

    Args:
        connection_id (UUID):
        review_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            review_id=review_id,
            client=client,
        )
    ).parsed
