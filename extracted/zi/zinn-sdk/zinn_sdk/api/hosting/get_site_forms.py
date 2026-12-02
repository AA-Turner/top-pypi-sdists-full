from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_forms import SiteForms
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/forms".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SiteForms | None:
    if response.status_code == 200:
        response_200 = SiteForms.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | SiteForms]:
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
) -> Response[Error | SiteForms]:
    """Get whether a site's own forms are on, and what its form needs.

     docs/1185. A static site's own `<form>` posts to `submitSiteForm` and is e-mailed to a mailbox on
    the site's own domain. `enabled` says whether the engine accepts that site's forms; `sitekey` is the
    PUBLIC Cloudflare Turnstile sitekey the page's widget carries (empty until forms were first switched
    on; the secret is never returned); `endpoint` is the form's `action`; `mailboxes` are the addresses
    a form may send to (active, receiving mailboxes on the site's own domain in the site's own
    organisation). `available` is `false` when there are none.

    `404` for a site that is not the caller's. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteForms]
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
) -> Error | SiteForms | None:
    """Get whether a site's own forms are on, and what its form needs.

     docs/1185. A static site's own `<form>` posts to `submitSiteForm` and is e-mailed to a mailbox on
    the site's own domain. `enabled` says whether the engine accepts that site's forms; `sitekey` is the
    PUBLIC Cloudflare Turnstile sitekey the page's widget carries (empty until forms were first switched
    on; the secret is never returned); `endpoint` is the form's `action`; `mailboxes` are the addresses
    a form may send to (active, receiving mailboxes on the site's own domain in the site's own
    organisation). `available` is `false` when there are none.

    `404` for a site that is not the caller's. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteForms
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteForms]:
    """Get whether a site's own forms are on, and what its form needs.

     docs/1185. A static site's own `<form>` posts to `submitSiteForm` and is e-mailed to a mailbox on
    the site's own domain. `enabled` says whether the engine accepts that site's forms; `sitekey` is the
    PUBLIC Cloudflare Turnstile sitekey the page's widget carries (empty until forms were first switched
    on; the secret is never returned); `endpoint` is the form's `action`; `mailboxes` are the addresses
    a form may send to (active, receiving mailboxes on the site's own domain in the site's own
    organisation). `available` is `false` when there are none.

    `404` for a site that is not the caller's. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteForms]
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
) -> Error | SiteForms | None:
    """Get whether a site's own forms are on, and what its form needs.

     docs/1185. A static site's own `<form>` posts to `submitSiteForm` and is e-mailed to a mailbox on
    the site's own domain. `enabled` says whether the engine accepts that site's forms; `sitekey` is the
    PUBLIC Cloudflare Turnstile sitekey the page's widget carries (empty until forms were first switched
    on; the secret is never returned); `endpoint` is the form's `action`; `mailboxes` are the addresses
    a form may send to (active, receiving mailboxes on the site's own domain in the site's own
    organisation). `available` is `false` when there are none.

    `404` for a site that is not the caller's. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteForms
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
