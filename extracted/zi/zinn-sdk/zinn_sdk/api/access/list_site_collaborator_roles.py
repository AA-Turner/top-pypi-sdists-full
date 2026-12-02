from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_collaborator_roles import SiteCollaboratorRoles
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/collaborator-roles".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteCollaboratorRoles | None:
    if response.status_code == 200:
        response_200 = SiteCollaboratorRoles.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteCollaboratorRoles]:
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
) -> Response[Error | SiteCollaboratorRoles]:
    """The per-site roles that may be granted here.

     The roles a collaborator may be given on this site, so a form offers only choices the engine will
    accept. Fixed today; it exists because the first time a plan tier or a reseller policy limits which
    per-site roles may be conferred, every screen that hardcoded three choices is silently wrong and one
    that asked is not.

    `collaborator_role_seeded` reports whether the underlying organisation role exists in this
    deployment. It distinguishes *"nobody has been granted anything yet"* from *"the role catalogue was
    never seeded, so every grant will fail to narrow"* — two states that otherwise look identical from
    an empty list.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteCollaboratorRoles]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteCollaboratorRoles | None:
    """The per-site roles that may be granted here.

     The roles a collaborator may be given on this site, so a form offers only choices the engine will
    accept. Fixed today; it exists because the first time a plan tier or a reseller policy limits which
    per-site roles may be conferred, every screen that hardcoded three choices is silently wrong and one
    that asked is not.

    `collaborator_role_seeded` reports whether the underlying organisation role exists in this
    deployment. It distinguishes *"nobody has been granted anything yet"* from *"the role catalogue was
    never seeded, so every grant will fail to narrow"* — two states that otherwise look identical from
    an empty list.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteCollaboratorRoles
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteCollaboratorRoles]:
    """The per-site roles that may be granted here.

     The roles a collaborator may be given on this site, so a form offers only choices the engine will
    accept. Fixed today; it exists because the first time a plan tier or a reseller policy limits which
    per-site roles may be conferred, every screen that hardcoded three choices is silently wrong and one
    that asked is not.

    `collaborator_role_seeded` reports whether the underlying organisation role exists in this
    deployment. It distinguishes *"nobody has been granted anything yet"* from *"the role catalogue was
    never seeded, so every grant will fail to narrow"* — two states that otherwise look identical from
    an empty list.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteCollaboratorRoles]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteCollaboratorRoles | None:
    """The per-site roles that may be granted here.

     The roles a collaborator may be given on this site, so a form offers only choices the engine will
    accept. Fixed today; it exists because the first time a plan tier or a reseller policy limits which
    per-site roles may be conferred, every screen that hardcoded three choices is silently wrong and one
    that asked is not.

    `collaborator_role_seeded` reports whether the underlying organisation role exists in this
    deployment. It distinguishes *"nobody has been granted anything yet"* from *"the role catalogue was
    never seeded, so every grant will fail to narrow"* — two states that otherwise look identical from
    an empty list.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteCollaboratorRoles
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
