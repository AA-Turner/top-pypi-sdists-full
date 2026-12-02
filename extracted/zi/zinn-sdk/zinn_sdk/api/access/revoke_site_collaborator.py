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
    site_id: UUID,
    grant_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/v1/sites/{site_id}/collaborators/{grant_id}".format(
            site_id=quote(str(site_id), safe=""),
            grant_id=quote(str(grant_id), safe=""),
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
    site_id: UUID,
    grant_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Any | Error]:
    """Revoke one person's access to this site.

     Ends the grant. The row is kept and marked revoked rather than deleted, so the audit question
    survives. When it was that person's last live grant in this organisation their `site_collaborator`
    membership is removed too — left behind it is a dormant unrestricted membership waiting for somebody
    to add a second role to it.

    Idempotent: revoking an already-revoked grant answers `204`, not `404` or `409`. A client retrying
    after a dropped response must not be told it failed.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        grant_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        grant_id=grant_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    grant_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Any | Error | None:
    """Revoke one person's access to this site.

     Ends the grant. The row is kept and marked revoked rather than deleted, so the audit question
    survives. When it was that person's last live grant in this organisation their `site_collaborator`
    membership is removed too — left behind it is a dormant unrestricted membership waiting for somebody
    to add a second role to it.

    Idempotent: revoking an already-revoked grant answers `204`, not `404` or `409`. A client retrying
    after a dropped response must not be told it failed.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        grant_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return sync_detailed(
        site_id=site_id,
        grant_id=grant_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    grant_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Any | Error]:
    """Revoke one person's access to this site.

     Ends the grant. The row is kept and marked revoked rather than deleted, so the audit question
    survives. When it was that person's last live grant in this organisation their `site_collaborator`
    membership is removed too — left behind it is a dormant unrestricted membership waiting for somebody
    to add a second role to it.

    Idempotent: revoking an already-revoked grant answers `204`, not `404` or `409`. A client retrying
    after a dropped response must not be told it failed.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        grant_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        grant_id=grant_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    grant_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Any | Error | None:
    """Revoke one person's access to this site.

     Ends the grant. The row is kept and marked revoked rather than deleted, so the audit question
    survives. When it was that person's last live grant in this organisation their `site_collaborator`
    membership is removed too — left behind it is a dormant unrestricted membership waiting for somebody
    to add a second role to it.

    Idempotent: revoking an already-revoked grant answers `204`, not `404` or `409`. A client retrying
    after a dropped response must not be told it failed.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        grant_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            grant_id=grant_id,
            client=client,
        )
    ).parsed
