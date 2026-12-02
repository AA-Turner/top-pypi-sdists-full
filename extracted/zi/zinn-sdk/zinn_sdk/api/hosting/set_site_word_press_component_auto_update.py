from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.set_site_word_press_component_auto_update_body import SetSiteWordPressComponentAutoUpdateBody
from ...models.site_word_press_update_policy import SiteWordPressUpdatePolicy
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: SetSiteWordPressComponentAutoUpdateBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/sites/{site_id}/wordpress/update-policy/components".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteWordPressUpdatePolicy | None:
    if response.status_code == 200:
        response_200 = SiteWordPressUpdatePolicy.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())

        return response_400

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteWordPressUpdatePolicy]:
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
    body: SetSiteWordPressComponentAutoUpdateBody,
) -> Response[Error | SiteWordPressUpdatePolicy]:
    """Switch one plugin's or theme's auto-update, as an exception to the site switch.

     P3-065. `on` or `off` stores an exception for this one plugin or theme; `default` removes it, so it
    follows the site-wide `plugins`/`themes` switch again. The whole policy is then applied to the site
    and the site re-read, like `setSiteWordPressUpdatePolicy`: the response is a fresh read, never an
    echo. ⛔ A later change of the site-wide policy keeps every exception. At most 500 exceptions per
    kind per site.

    ⛔ **Fleet only** — refused where `wp_update_policy` is `false`. Requires `sites.view` and
    `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SetSiteWordPressComponentAutoUpdateBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteWordPressUpdatePolicy]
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
    body: SetSiteWordPressComponentAutoUpdateBody,
) -> Error | SiteWordPressUpdatePolicy | None:
    """Switch one plugin's or theme's auto-update, as an exception to the site switch.

     P3-065. `on` or `off` stores an exception for this one plugin or theme; `default` removes it, so it
    follows the site-wide `plugins`/`themes` switch again. The whole policy is then applied to the site
    and the site re-read, like `setSiteWordPressUpdatePolicy`: the response is a fresh read, never an
    echo. ⛔ A later change of the site-wide policy keeps every exception. At most 500 exceptions per
    kind per site.

    ⛔ **Fleet only** — refused where `wp_update_policy` is `false`. Requires `sites.view` and
    `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SetSiteWordPressComponentAutoUpdateBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteWordPressUpdatePolicy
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
    body: SetSiteWordPressComponentAutoUpdateBody,
) -> Response[Error | SiteWordPressUpdatePolicy]:
    """Switch one plugin's or theme's auto-update, as an exception to the site switch.

     P3-065. `on` or `off` stores an exception for this one plugin or theme; `default` removes it, so it
    follows the site-wide `plugins`/`themes` switch again. The whole policy is then applied to the site
    and the site re-read, like `setSiteWordPressUpdatePolicy`: the response is a fresh read, never an
    echo. ⛔ A later change of the site-wide policy keeps every exception. At most 500 exceptions per
    kind per site.

    ⛔ **Fleet only** — refused where `wp_update_policy` is `false`. Requires `sites.view` and
    `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SetSiteWordPressComponentAutoUpdateBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteWordPressUpdatePolicy]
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
    body: SetSiteWordPressComponentAutoUpdateBody,
) -> Error | SiteWordPressUpdatePolicy | None:
    """Switch one plugin's or theme's auto-update, as an exception to the site switch.

     P3-065. `on` or `off` stores an exception for this one plugin or theme; `default` removes it, so it
    follows the site-wide `plugins`/`themes` switch again. The whole policy is then applied to the site
    and the site re-read, like `setSiteWordPressUpdatePolicy`: the response is a fresh read, never an
    echo. ⛔ A later change of the site-wide policy keeps every exception. At most 500 exceptions per
    kind per site.

    ⛔ **Fleet only** — refused where `wp_update_policy` is `false`. Requires `sites.view` and
    `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SetSiteWordPressComponentAutoUpdateBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteWordPressUpdatePolicy
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
