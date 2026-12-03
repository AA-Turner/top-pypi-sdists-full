from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    site_build_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/v1/ai/site-builds/{site_build_id}".format(
            site_build_id=quote(str(site_build_id), safe=""),
        ),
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

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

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
    site_build_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Any | Error]:
    """Delete an AI-built site draft.

     Removes the build from the organization's list and deletes its stored content: the generated files,
    its images, the brief it was made from and any bundle a publish left in storage. After this the
    build answers `404` everywhere.

    **A site the build was published to is not touched**: its files live on that site's host, and
    nothing here changes them. The record that the build existed, what it cost and where it was
    published is kept, so the builder's spend total and the publication history stay true.

    Refused with `409` while the build is still being generated, is waiting for you, or has a
    publication in progress; try again when that finishes. A build in another organization is a `404`.
    Requires `sites.create`.

    Args:
        site_build_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
    """

    kwargs = _get_kwargs(
        site_build_id=site_build_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_build_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Any | Error | None:
    """Delete an AI-built site draft.

     Removes the build from the organization's list and deletes its stored content: the generated files,
    its images, the brief it was made from and any bundle a publish left in storage. After this the
    build answers `404` everywhere.

    **A site the build was published to is not touched**: its files live on that site's host, and
    nothing here changes them. The record that the build existed, what it cost and where it was
    published is kept, so the builder's spend total and the publication history stay true.

    Refused with `409` while the build is still being generated, is waiting for you, or has a
    publication in progress; try again when that finishes. A build in another organization is a `404`.
    Requires `sites.create`.

    Args:
        site_build_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return sync_detailed(
        site_build_id=site_build_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_build_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Any | Error]:
    """Delete an AI-built site draft.

     Removes the build from the organization's list and deletes its stored content: the generated files,
    its images, the brief it was made from and any bundle a publish left in storage. After this the
    build answers `404` everywhere.

    **A site the build was published to is not touched**: its files live on that site's host, and
    nothing here changes them. The record that the build existed, what it cost and where it was
    published is kept, so the builder's spend total and the publication history stay true.

    Refused with `409` while the build is still being generated, is waiting for you, or has a
    publication in progress; try again when that finishes. A build in another organization is a `404`.
    Requires `sites.create`.

    Args:
        site_build_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
    """

    kwargs = _get_kwargs(
        site_build_id=site_build_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_build_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Any | Error | None:
    """Delete an AI-built site draft.

     Removes the build from the organization's list and deletes its stored content: the generated files,
    its images, the brief it was made from and any bundle a publish left in storage. After this the
    build answers `404` everywhere.

    **A site the build was published to is not touched**: its files live on that site's host, and
    nothing here changes them. The record that the build existed, what it cost and where it was
    published is kept, so the builder's spend total and the publication history stay true.

    Refused with `409` while the build is still being generated, is waiting for you, or has a
    publication in progress; try again when that finishes. A build in another organization is a `404`.
    Requires `sites.create`.

    Args:
        site_build_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return (
        await asyncio_detailed(
            site_build_id=site_build_id,
            client=client,
        )
    ).parsed
