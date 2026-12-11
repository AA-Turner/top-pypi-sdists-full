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
    shot_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/seo-autopilot/how-to-shots/{shot_id}".format(
            shot_id=quote(str(shot_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | None:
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
    shot_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error]:
    """One how-to picture of a directory's sign-up walk (JPEG).

     Public (an image tag carries no token): catalogue data, the same for every customer, a third-party
    directory's page walked with our own brand's details and every form field blurred. The id changes
    when the picture is re-taken, so the response is immutable.

    Args:
        shot_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error]
    """

    kwargs = _get_kwargs(
        shot_id=shot_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    shot_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | None:
    """One how-to picture of a directory's sign-up walk (JPEG).

     Public (an image tag carries no token): catalogue data, the same for every customer, a third-party
    directory's page walked with our own brand's details and every form field blurred. The id changes
    when the picture is re-taken, so the response is immutable.

    Args:
        shot_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error
    """

    return sync_detailed(
        shot_id=shot_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    shot_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error]:
    """One how-to picture of a directory's sign-up walk (JPEG).

     Public (an image tag carries no token): catalogue data, the same for every customer, a third-party
    directory's page walked with our own brand's details and every form field blurred. The id changes
    when the picture is re-taken, so the response is immutable.

    Args:
        shot_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error]
    """

    kwargs = _get_kwargs(
        shot_id=shot_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    shot_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | None:
    """One how-to picture of a directory's sign-up walk (JPEG).

     Public (an image tag carries no token): catalogue data, the same for every customer, a third-party
    directory's page walked with our own brand's details and every form field blurred. The id changes
    when the picture is re-taken, so the response is immutable.

    Args:
        shot_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error
    """

    return (
        await asyncio_detailed(
            shot_id=shot_id,
            client=client,
        )
    ).parsed
