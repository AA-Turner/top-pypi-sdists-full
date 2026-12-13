from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.social_bulk_request import SocialBulkRequest
from ...models.social_bulk_result import SocialBulkResult
from ...types import Response


def _get_kwargs(
    *,
    body: SocialBulkRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/social/bulk",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SocialBulkResult | None:
    if response.status_code == 200:
        response_200 = SocialBulkResult.from_dict(response.json())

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


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SocialBulkResult]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SocialBulkRequest,
) -> Response[Error | SocialBulkResult]:
    """Check or import a CSV file of posts, one row per post (row 6).

     The header row names the columns, in any order: `text`, `channels` (connection id,
    connection label, or a network key such as `bluesky` when the organisation has exactly one
    connection on it; several separated by `;`, `|` or `,`), `time` (`YYYY-MM-DD HH:MM`, an
    offset optional), `timezone`, `link`, `first_comment` and `media` (media-library ids).
    Every row runs through the same composer as the Write screen and gets its own result.
    `dry_run` (the default) checks and writes nothing; an import writes every row or none, so
    any refused row means `imported: 0`. A row already imported (same content) is refused as
    `already_imported`, so uploading a file twice never doubles a post. At most 1,000 rows.

    Args:
        body (SocialBulkRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SocialBulkResult]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: SocialBulkRequest,
) -> Error | SocialBulkResult | None:
    """Check or import a CSV file of posts, one row per post (row 6).

     The header row names the columns, in any order: `text`, `channels` (connection id,
    connection label, or a network key such as `bluesky` when the organisation has exactly one
    connection on it; several separated by `;`, `|` or `,`), `time` (`YYYY-MM-DD HH:MM`, an
    offset optional), `timezone`, `link`, `first_comment` and `media` (media-library ids).
    Every row runs through the same composer as the Write screen and gets its own result.
    `dry_run` (the default) checks and writes nothing; an import writes every row or none, so
    any refused row means `imported: 0`. A row already imported (same content) is refused as
    `already_imported`, so uploading a file twice never doubles a post. At most 1,000 rows.

    Args:
        body (SocialBulkRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SocialBulkResult
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SocialBulkRequest,
) -> Response[Error | SocialBulkResult]:
    """Check or import a CSV file of posts, one row per post (row 6).

     The header row names the columns, in any order: `text`, `channels` (connection id,
    connection label, or a network key such as `bluesky` when the organisation has exactly one
    connection on it; several separated by `;`, `|` or `,`), `time` (`YYYY-MM-DD HH:MM`, an
    offset optional), `timezone`, `link`, `first_comment` and `media` (media-library ids).
    Every row runs through the same composer as the Write screen and gets its own result.
    `dry_run` (the default) checks and writes nothing; an import writes every row or none, so
    any refused row means `imported: 0`. A row already imported (same content) is refused as
    `already_imported`, so uploading a file twice never doubles a post. At most 1,000 rows.

    Args:
        body (SocialBulkRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SocialBulkResult]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: SocialBulkRequest,
) -> Error | SocialBulkResult | None:
    """Check or import a CSV file of posts, one row per post (row 6).

     The header row names the columns, in any order: `text`, `channels` (connection id,
    connection label, or a network key such as `bluesky` when the organisation has exactly one
    connection on it; several separated by `;`, `|` or `,`), `time` (`YYYY-MM-DD HH:MM`, an
    offset optional), `timezone`, `link`, `first_comment` and `media` (media-library ids).
    Every row runs through the same composer as the Write screen and gets its own result.
    `dry_run` (the default) checks and writes nothing; an import writes every row or none, so
    any refused row means `imported: 0`. A row already imported (same content) is refused as
    `already_imported`, so uploading a file twice never doubles a post. At most 1,000 rows.

    Args:
        body (SocialBulkRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SocialBulkResult
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
