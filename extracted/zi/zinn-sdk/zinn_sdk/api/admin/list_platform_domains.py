from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_platform_domains_response_200 import ListPlatformDomainsResponse200
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/platform-domains",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListPlatformDomainsResponse200 | None:
    if response.status_code == 200:
        response_200 = ListPlatformDomainsResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ListPlatformDomainsResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListPlatformDomainsResponse200]:
    """The domains the platform owns for itself (staff).

     Infrastructure we registered in our own name — `zinnpreview.com`, the domain every customer's
    preview URL hangs off — as distinct from `/v1/admin/domains/*`, which is about the domains we
    **sell**. Requires `platform.domains.view` granted through a staff org.

    ⛔ This exists because a domain bought by hand and typed into a config file is a dependency nobody
    can see: nothing watches its expiry, nothing notices its delegation drifting, and the first signal
    that it lapsed is every customer's preview URL going dark on the same morning. A row here gets the
    renewal scheduler, the delegation watch and the audit log for free.

    `is_preview_domain` marks the row the preview estate currently depends on, so its expiry reads as
    what it is rather than as a routine renewal.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListPlatformDomainsResponse200]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | ListPlatformDomainsResponse200 | None:
    """The domains the platform owns for itself (staff).

     Infrastructure we registered in our own name — `zinnpreview.com`, the domain every customer's
    preview URL hangs off — as distinct from `/v1/admin/domains/*`, which is about the domains we
    **sell**. Requires `platform.domains.view` granted through a staff org.

    ⛔ This exists because a domain bought by hand and typed into a config file is a dependency nobody
    can see: nothing watches its expiry, nothing notices its delegation drifting, and the first signal
    that it lapsed is every customer's preview URL going dark on the same morning. A row here gets the
    renewal scheduler, the delegation watch and the audit log for free.

    `is_preview_domain` marks the row the preview estate currently depends on, so its expiry reads as
    what it is rather than as a routine renewal.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListPlatformDomainsResponse200
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListPlatformDomainsResponse200]:
    """The domains the platform owns for itself (staff).

     Infrastructure we registered in our own name — `zinnpreview.com`, the domain every customer's
    preview URL hangs off — as distinct from `/v1/admin/domains/*`, which is about the domains we
    **sell**. Requires `platform.domains.view` granted through a staff org.

    ⛔ This exists because a domain bought by hand and typed into a config file is a dependency nobody
    can see: nothing watches its expiry, nothing notices its delegation drifting, and the first signal
    that it lapsed is every customer's preview URL going dark on the same morning. A row here gets the
    renewal scheduler, the delegation watch and the audit log for free.

    `is_preview_domain` marks the row the preview estate currently depends on, so its expiry reads as
    what it is rather than as a routine renewal.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListPlatformDomainsResponse200]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | ListPlatformDomainsResponse200 | None:
    """The domains the platform owns for itself (staff).

     Infrastructure we registered in our own name — `zinnpreview.com`, the domain every customer's
    preview URL hangs off — as distinct from `/v1/admin/domains/*`, which is about the domains we
    **sell**. Requires `platform.domains.view` granted through a staff org.

    ⛔ This exists because a domain bought by hand and typed into a config file is a dependency nobody
    can see: nothing watches its expiry, nothing notices its delegation drifting, and the first signal
    that it lapsed is every customer's preview URL going dark on the same morning. A row here gets the
    renewal scheduler, the delegation watch and the audit log for free.

    `is_preview_domain` marks the row the preview estate currently depends on, so its expiry reads as
    what it is rather than as a routine renewal.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListPlatformDomainsResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
