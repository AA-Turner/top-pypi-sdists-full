from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_build_envelope import SiteBuildEnvelope
from ...models.site_build_file import SiteBuildFile
from ...types import Response


def _get_kwargs(
    site_build_id: UUID,
    *,
    body: SiteBuildFile,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/ai/site-builds/{site_build_id}/files".format(
            site_build_id=quote(str(site_build_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteBuildEnvelope | None:
    if response.status_code == 200:
        response_200 = SiteBuildEnvelope.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteBuildEnvelope]:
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
    body: SiteBuildFile,
) -> Response[Error | SiteBuildEnvelope]:
    """Replace one generated file's contents.

     Writes `content` to `path` in this draft, creating the file if it does not exist. Adding
    `robots.txt` to a generated site is the same act as correcting `index.html`, so both are allowed;
    the size and file-count caps are what bound it.

    The path goes through the same validator the builder's own output does — relative, no traversal, and
    a suffix a static host will serve and that cannot execute on our side. Images cannot be edited here
    because they are not text.

    **Refused on a published build** (`published`). A published draft's files are what visitors are
    seeing; editing them here would make the record disagree with the live site silently, until somebody
    republished for an unrelated reason.

    Requires `sites.create`.

    Args:
        site_build_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteBuildFile):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteBuildEnvelope]
    """

    kwargs = _get_kwargs(
        site_build_id=site_build_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_build_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteBuildFile,
) -> Error | SiteBuildEnvelope | None:
    """Replace one generated file's contents.

     Writes `content` to `path` in this draft, creating the file if it does not exist. Adding
    `robots.txt` to a generated site is the same act as correcting `index.html`, so both are allowed;
    the size and file-count caps are what bound it.

    The path goes through the same validator the builder's own output does — relative, no traversal, and
    a suffix a static host will serve and that cannot execute on our side. Images cannot be edited here
    because they are not text.

    **Refused on a published build** (`published`). A published draft's files are what visitors are
    seeing; editing them here would make the record disagree with the live site silently, until somebody
    republished for an unrelated reason.

    Requires `sites.create`.

    Args:
        site_build_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteBuildFile):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteBuildEnvelope
    """

    return sync_detailed(
        site_build_id=site_build_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    site_build_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteBuildFile,
) -> Response[Error | SiteBuildEnvelope]:
    """Replace one generated file's contents.

     Writes `content` to `path` in this draft, creating the file if it does not exist. Adding
    `robots.txt` to a generated site is the same act as correcting `index.html`, so both are allowed;
    the size and file-count caps are what bound it.

    The path goes through the same validator the builder's own output does — relative, no traversal, and
    a suffix a static host will serve and that cannot execute on our side. Images cannot be edited here
    because they are not text.

    **Refused on a published build** (`published`). A published draft's files are what visitors are
    seeing; editing them here would make the record disagree with the live site silently, until somebody
    republished for an unrelated reason.

    Requires `sites.create`.

    Args:
        site_build_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteBuildFile):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteBuildEnvelope]
    """

    kwargs = _get_kwargs(
        site_build_id=site_build_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_build_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteBuildFile,
) -> Error | SiteBuildEnvelope | None:
    """Replace one generated file's contents.

     Writes `content` to `path` in this draft, creating the file if it does not exist. Adding
    `robots.txt` to a generated site is the same act as correcting `index.html`, so both are allowed;
    the size and file-count caps are what bound it.

    The path goes through the same validator the builder's own output does — relative, no traversal, and
    a suffix a static host will serve and that cannot execute on our side. Images cannot be edited here
    because they are not text.

    **Refused on a published build** (`published`). A published draft's files are what visitors are
    seeing; editing them here would make the record disagree with the live site silently, until somebody
    republished for an unrelated reason.

    Requires `sites.create`.

    Args:
        site_build_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteBuildFile):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteBuildEnvelope
    """

    return (
        await asyncio_detailed(
            site_build_id=site_build_id,
            client=client,
            body=body,
        )
    ).parsed
