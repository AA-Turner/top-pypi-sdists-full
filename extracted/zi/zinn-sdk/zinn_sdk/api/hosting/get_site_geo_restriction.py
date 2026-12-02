from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_geo_restriction import SiteGeoRestriction
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/geo-restriction".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteGeoRestriction | None:
    if response.status_code == 200:
        response_200 = SiteGeoRestriction.from_dict(response.json())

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
) -> Response[Error | SiteGeoRestriction]:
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
) -> Response[Error | SiteGeoRestriction]:
    """Which countries may reach this site.

     The site's country rule and what each enforcement layer is doing about it.

    **Not under `/cdn/`, deliberately.** A country rule is a *site* control with up to two enforcement
    points — the CDN edge and the origin server — and a site with no CDN still gets it at the origin. It
    applies on every product line.

    **The edge state is read from the provider, not from our record.** "We asked for it" and "it is set"
    are different claims: they diverge when a customer edits the rule in their own CDN dashboard, after
    a CDN switch, or after a failed apply. Read `edge` and `origin` separately — a rule live at one
    layer only is a real, partial state, and `enforcing: false` with a `detail` means the layer is not
    protecting the site whatever `mode` says. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteGeoRestriction]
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
) -> Error | SiteGeoRestriction | None:
    """Which countries may reach this site.

     The site's country rule and what each enforcement layer is doing about it.

    **Not under `/cdn/`, deliberately.** A country rule is a *site* control with up to two enforcement
    points — the CDN edge and the origin server — and a site with no CDN still gets it at the origin. It
    applies on every product line.

    **The edge state is read from the provider, not from our record.** "We asked for it" and "it is set"
    are different claims: they diverge when a customer edits the rule in their own CDN dashboard, after
    a CDN switch, or after a failed apply. Read `edge` and `origin` separately — a rule live at one
    layer only is a real, partial state, and `enforcing: false` with a `detail` means the layer is not
    protecting the site whatever `mode` says. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteGeoRestriction
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteGeoRestriction]:
    """Which countries may reach this site.

     The site's country rule and what each enforcement layer is doing about it.

    **Not under `/cdn/`, deliberately.** A country rule is a *site* control with up to two enforcement
    points — the CDN edge and the origin server — and a site with no CDN still gets it at the origin. It
    applies on every product line.

    **The edge state is read from the provider, not from our record.** "We asked for it" and "it is set"
    are different claims: they diverge when a customer edits the rule in their own CDN dashboard, after
    a CDN switch, or after a failed apply. Read `edge` and `origin` separately — a rule live at one
    layer only is a real, partial state, and `enforcing: false` with a `detail` means the layer is not
    protecting the site whatever `mode` says. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteGeoRestriction]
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
) -> Error | SiteGeoRestriction | None:
    """Which countries may reach this site.

     The site's country rule and what each enforcement layer is doing about it.

    **Not under `/cdn/`, deliberately.** A country rule is a *site* control with up to two enforcement
    points — the CDN edge and the origin server — and a site with no CDN still gets it at the origin. It
    applies on every product line.

    **The edge state is read from the provider, not from our record.** "We asked for it" and "it is set"
    are different claims: they diverge when a customer edits the rule in their own CDN dashboard, after
    a CDN switch, or after a failed apply. Read `edge` and `origin` separately — a rule live at one
    layer only is a real, partial state, and `enforcing: false` with a `detail` means the layer is not
    protecting the site whatever `mode` says. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteGeoRestriction
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
