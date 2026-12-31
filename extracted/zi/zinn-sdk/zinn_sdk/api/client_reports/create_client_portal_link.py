from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.client_portal_link import ClientPortalLink
from ...models.create_client_portal_link_body import CreateClientPortalLinkBody
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    client_id: UUID,
    *,
    body: CreateClientPortalLinkBody | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/client-reports/clients/{client_id}/portal-links".format(
            client_id=quote(str(client_id), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ClientPortalLink | Error | None:
    if response.status_code == 201:
        response_201 = ClientPortalLink.from_dict(response.json())

        return response_201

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
) -> Response[ClientPortalLink | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    client_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CreateClientPortalLinkBody | Unset = UNSET,
) -> Response[ClientPortalLink | Error]:
    """Make a link to the client's own page of reports, under the agency's brand.

     One address the client bookmarks once: every ready report made for them appears there, newest first,
    with its PDF. Read-only, white label, `noindex`. Optionally expiring (1 to 3650 days). A link nobody
    opens for 12 months ends by itself (`ends_at`) and can be turned on again with
    `reactivateClientPortalLink`. At most 20 live links per client. Requires `sites.create`.

    Args:
        client_id (UUID):
        body (CreateClientPortalLinkBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ClientPortalLink | Error]
    """

    kwargs = _get_kwargs(
        client_id=client_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    client_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CreateClientPortalLinkBody | Unset = UNSET,
) -> ClientPortalLink | Error | None:
    """Make a link to the client's own page of reports, under the agency's brand.

     One address the client bookmarks once: every ready report made for them appears there, newest first,
    with its PDF. Read-only, white label, `noindex`. Optionally expiring (1 to 3650 days). A link nobody
    opens for 12 months ends by itself (`ends_at`) and can be turned on again with
    `reactivateClientPortalLink`. At most 20 live links per client. Requires `sites.create`.

    Args:
        client_id (UUID):
        body (CreateClientPortalLinkBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ClientPortalLink | Error
    """

    return sync_detailed(
        client_id=client_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    client_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CreateClientPortalLinkBody | Unset = UNSET,
) -> Response[ClientPortalLink | Error]:
    """Make a link to the client's own page of reports, under the agency's brand.

     One address the client bookmarks once: every ready report made for them appears there, newest first,
    with its PDF. Read-only, white label, `noindex`. Optionally expiring (1 to 3650 days). A link nobody
    opens for 12 months ends by itself (`ends_at`) and can be turned on again with
    `reactivateClientPortalLink`. At most 20 live links per client. Requires `sites.create`.

    Args:
        client_id (UUID):
        body (CreateClientPortalLinkBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ClientPortalLink | Error]
    """

    kwargs = _get_kwargs(
        client_id=client_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    client_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CreateClientPortalLinkBody | Unset = UNSET,
) -> ClientPortalLink | Error | None:
    """Make a link to the client's own page of reports, under the agency's brand.

     One address the client bookmarks once: every ready report made for them appears there, newest first,
    with its PDF. Read-only, white label, `noindex`. Optionally expiring (1 to 3650 days). A link nobody
    opens for 12 months ends by itself (`ends_at`) and can be turned on again with
    `reactivateClientPortalLink`. At most 20 live links per client. Requires `sites.create`.

    Args:
        client_id (UUID):
        body (CreateClientPortalLinkBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ClientPortalLink | Error
    """

    return (
        await asyncio_detailed(
            client_id=client_id,
            client=client,
            body=body,
        )
    ).parsed
