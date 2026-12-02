from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_panel_session import SitePanelSession
from ...models.site_panel_session_create import SitePanelSessionCreate
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: SitePanelSessionCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/panel-sessions".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SitePanelSession | None:
    if response.status_code == 200:
        response_200 = SitePanelSession.from_dict(response.json())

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

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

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
) -> Response[Error | SitePanelSession]:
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
    body: SitePanelSessionCreate,
) -> Response[Error | SitePanelSession]:
    """Mint one single-use panel link, at the moment the customer clicks.

     Returns a freshly minted single-use SSO link into **one** of the site's per-site tools — phpMyAdmin
    or the File Manager — for the caller to open immediately.

    **Why this exists rather than reusing `getSiteDatabase`.** The links that endpoint returns are
    single-use and expire in **180 seconds**, deliberately: a panel link that still works tomorrow is a
    credential. Rendering one into an `<a href>` on page load therefore hands the customer something
    that is dead before they have read the card — they click four minutes later and are told the token
    expired, which reads to them as being asked to log in. This endpoint moves the mint to the click, so
    the token's whole life is one redirect.

    Same authority as `getSiteDatabase`: **both** `sites.view` and `sites.panel_access`, RLS-scoped on
    the narrower key, so holding `sites.panel_access` in one org can never mint a link for another org's
    site. An out-of-scope or unknown id is a `404`, never a `403`, so this cannot be used to discover
    that a site exists.

    `POST` because it is **not idempotent**: every call writes a new single-use token to the hosting
    box. A `GET` would be re-issued by a prefetch, a proxy or the back button, burning a token each
    time.

    A site with no panel to open is a `409` carrying the same sentence the Tools card shows — never a
    `200` with a null URL.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SitePanelSessionCreate): Which of the site's three per-site tools to open.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SitePanelSession]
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
    body: SitePanelSessionCreate,
) -> Error | SitePanelSession | None:
    """Mint one single-use panel link, at the moment the customer clicks.

     Returns a freshly minted single-use SSO link into **one** of the site's per-site tools — phpMyAdmin
    or the File Manager — for the caller to open immediately.

    **Why this exists rather than reusing `getSiteDatabase`.** The links that endpoint returns are
    single-use and expire in **180 seconds**, deliberately: a panel link that still works tomorrow is a
    credential. Rendering one into an `<a href>` on page load therefore hands the customer something
    that is dead before they have read the card — they click four minutes later and are told the token
    expired, which reads to them as being asked to log in. This endpoint moves the mint to the click, so
    the token's whole life is one redirect.

    Same authority as `getSiteDatabase`: **both** `sites.view` and `sites.panel_access`, RLS-scoped on
    the narrower key, so holding `sites.panel_access` in one org can never mint a link for another org's
    site. An out-of-scope or unknown id is a `404`, never a `403`, so this cannot be used to discover
    that a site exists.

    `POST` because it is **not idempotent**: every call writes a new single-use token to the hosting
    box. A `GET` would be re-issued by a prefetch, a proxy or the back button, burning a token each
    time.

    A site with no panel to open is a `409` carrying the same sentence the Tools card shows — never a
    `200` with a null URL.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SitePanelSessionCreate): Which of the site's three per-site tools to open.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SitePanelSession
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
    body: SitePanelSessionCreate,
) -> Response[Error | SitePanelSession]:
    """Mint one single-use panel link, at the moment the customer clicks.

     Returns a freshly minted single-use SSO link into **one** of the site's per-site tools — phpMyAdmin
    or the File Manager — for the caller to open immediately.

    **Why this exists rather than reusing `getSiteDatabase`.** The links that endpoint returns are
    single-use and expire in **180 seconds**, deliberately: a panel link that still works tomorrow is a
    credential. Rendering one into an `<a href>` on page load therefore hands the customer something
    that is dead before they have read the card — they click four minutes later and are told the token
    expired, which reads to them as being asked to log in. This endpoint moves the mint to the click, so
    the token's whole life is one redirect.

    Same authority as `getSiteDatabase`: **both** `sites.view` and `sites.panel_access`, RLS-scoped on
    the narrower key, so holding `sites.panel_access` in one org can never mint a link for another org's
    site. An out-of-scope or unknown id is a `404`, never a `403`, so this cannot be used to discover
    that a site exists.

    `POST` because it is **not idempotent**: every call writes a new single-use token to the hosting
    box. A `GET` would be re-issued by a prefetch, a proxy or the back button, burning a token each
    time.

    A site with no panel to open is a `409` carrying the same sentence the Tools card shows — never a
    `200` with a null URL.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SitePanelSessionCreate): Which of the site's three per-site tools to open.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SitePanelSession]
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
    body: SitePanelSessionCreate,
) -> Error | SitePanelSession | None:
    """Mint one single-use panel link, at the moment the customer clicks.

     Returns a freshly minted single-use SSO link into **one** of the site's per-site tools — phpMyAdmin
    or the File Manager — for the caller to open immediately.

    **Why this exists rather than reusing `getSiteDatabase`.** The links that endpoint returns are
    single-use and expire in **180 seconds**, deliberately: a panel link that still works tomorrow is a
    credential. Rendering one into an `<a href>` on page load therefore hands the customer something
    that is dead before they have read the card — they click four minutes later and are told the token
    expired, which reads to them as being asked to log in. This endpoint moves the mint to the click, so
    the token's whole life is one redirect.

    Same authority as `getSiteDatabase`: **both** `sites.view` and `sites.panel_access`, RLS-scoped on
    the narrower key, so holding `sites.panel_access` in one org can never mint a link for another org's
    site. An out-of-scope or unknown id is a `404`, never a `403`, so this cannot be used to discover
    that a site exists.

    `POST` because it is **not idempotent**: every call writes a new single-use token to the hosting
    box. A `GET` would be re-issued by a prefetch, a proxy or the back button, burning a token each
    time.

    A site with no panel to open is a `409` carrying the same sentence the Tools card shows — never a
    `200` with a null URL.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SitePanelSessionCreate): Which of the site's three per-site tools to open.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SitePanelSession
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
