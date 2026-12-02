from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.restore_site_from_offsite_body import RestoreSiteFromOffsiteBody
from ...models.restore_site_from_offsite_response_202 import RestoreSiteFromOffsiteResponse202
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: RestoreSiteFromOffsiteBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/offsite/restore".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | RestoreSiteFromOffsiteResponse202 | None:
    if response.status_code == 202:
        response_202 = RestoreSiteFromOffsiteResponse202.from_dict(response.json())

        return response_202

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | RestoreSiteFromOffsiteResponse202]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: RestoreSiteFromOffsiteBody,
) -> Response[Error | RestoreSiteFromOffsiteResponse202]:
    """Overwrite the site from a copy held in the customer's own storage.

     Destructive: the site's current files and database are replaced. Each archive is decrypted and its
    HMAC verified before the restore can use a byte of it; a copy altered at the destination is refused.
    Incremental copies restore with every archive they depend on. Requires `hosting.backup.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (RestoreSiteFromOffsiteBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RestoreSiteFromOffsiteResponse202]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: RestoreSiteFromOffsiteBody,
) -> Error | RestoreSiteFromOffsiteResponse202 | None:
    """Overwrite the site from a copy held in the customer's own storage.

     Destructive: the site's current files and database are replaced. Each archive is decrypted and its
    HMAC verified before the restore can use a byte of it; a copy altered at the destination is refused.
    Incremental copies restore with every archive they depend on. Requires `hosting.backup.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (RestoreSiteFromOffsiteBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RestoreSiteFromOffsiteResponse202
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: RestoreSiteFromOffsiteBody,
) -> Response[Error | RestoreSiteFromOffsiteResponse202]:
    """Overwrite the site from a copy held in the customer's own storage.

     Destructive: the site's current files and database are replaced. Each archive is decrypted and its
    HMAC verified before the restore can use a byte of it; a copy altered at the destination is refused.
    Incremental copies restore with every archive they depend on. Requires `hosting.backup.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (RestoreSiteFromOffsiteBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RestoreSiteFromOffsiteResponse202]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: RestoreSiteFromOffsiteBody,
) -> Error | RestoreSiteFromOffsiteResponse202 | None:
    """Overwrite the site from a copy held in the customer's own storage.

     Destructive: the site's current files and database are replaced. Each archive is decrypted and its
    HMAC verified before the restore can use a byte of it; a copy altered at the destination is refused.
    Incremental copies restore with every archive they depend on. Requires `hosting.backup.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (RestoreSiteFromOffsiteBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RestoreSiteFromOffsiteResponse202
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
