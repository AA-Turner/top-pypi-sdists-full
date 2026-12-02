from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_cms_target import SiteCmsTarget
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/cms-target".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SiteCmsTarget | None:
    if response.status_code == 200:
        response_200 = SiteCmsTarget.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteCmsTarget]:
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
) -> Response[Error | SiteCmsTarget]:
    """Where this site's posts go.

     The site's content target. Gated on `links.view`.

    ⛔ A site with no configured target is **200, not 404**. Most WordPress sites on our own fleet need
    no configuration at all — we hold a managed shell on the box, so the target is derived from the site
    — and the response then describes that derived target and its capabilities with `hasCredential:
    false`. Treating "no row" as "no target" would report most of the estate as unconfigured.

    ⛔ No secret is ever returned, in any form — not masked, not last-four. `hasCredential` is a boolean
    and the only consumer of the value is the adapter making the call.

    Args:
        site_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteCmsTarget]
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
) -> Error | SiteCmsTarget | None:
    """Where this site's posts go.

     The site's content target. Gated on `links.view`.

    ⛔ A site with no configured target is **200, not 404**. Most WordPress sites on our own fleet need
    no configuration at all — we hold a managed shell on the box, so the target is derived from the site
    — and the response then describes that derived target and its capabilities with `hasCredential:
    false`. Treating "no row" as "no target" would report most of the estate as unconfigured.

    ⛔ No secret is ever returned, in any form — not masked, not last-four. `hasCredential` is a boolean
    and the only consumer of the value is the adapter making the call.

    Args:
        site_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteCmsTarget
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteCmsTarget]:
    """Where this site's posts go.

     The site's content target. Gated on `links.view`.

    ⛔ A site with no configured target is **200, not 404**. Most WordPress sites on our own fleet need
    no configuration at all — we hold a managed shell on the box, so the target is derived from the site
    — and the response then describes that derived target and its capabilities with `hasCredential:
    false`. Treating "no row" as "no target" would report most of the estate as unconfigured.

    ⛔ No secret is ever returned, in any form — not masked, not last-four. `hasCredential` is a boolean
    and the only consumer of the value is the adapter making the call.

    Args:
        site_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteCmsTarget]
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
) -> Error | SiteCmsTarget | None:
    """Where this site's posts go.

     The site's content target. Gated on `links.view`.

    ⛔ A site with no configured target is **200, not 404**. Most WordPress sites on our own fleet need
    no configuration at all — we hold a managed shell on the box, so the target is derived from the site
    — and the response then describes that derived target and its capabilities with `hasCredential:
    false`. Treating "no row" as "no target" would report most of the estate as unconfigured.

    ⛔ No secret is ever returned, in any form — not masked, not last-four. `hasCredential` is a boolean
    and the only consumer of the value is the adapter making the call.

    Args:
        site_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteCmsTarget
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
