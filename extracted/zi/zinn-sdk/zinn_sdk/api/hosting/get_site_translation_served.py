from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_translation_served import SiteTranslationServed
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/translation/served".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteTranslationServed | None:
    if response.status_code == 200:
        response_200 = SiteTranslationServed.from_dict(response.json())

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
) -> Response[Error | SiteTranslationServed]:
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
) -> Response[Error | SiteTranslationServed]:
    """The languages this site publishes, for the site itself to follow.

     The `served_locales` the customer chose on the site's Translation tab. **The Zinn® Translate plugin
    publishes exactly this list** when it is connected to a Zinn Digital® plan — it asks when it
    connects and then hourly, keeps the answer, and never asks during a page load.

    A separate read from `getSiteTranslation` on purpose: that payload counts every translation the site
    has to report per-language progress, and this one is asked hourly by every connected site, so it
    answers from one row.

    ⛔ **An empty list means publish none** — never "all". A site with no Site Translation answers `200`
    with `state: disabled` and an empty list rather than a `403`, so the plugin can tell "publish
    nothing" apart from "could not ask"; nothing paid for is returned here. Requires `sites.view`, the
    same scope as the bundle.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteTranslationServed]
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
) -> Error | SiteTranslationServed | None:
    """The languages this site publishes, for the site itself to follow.

     The `served_locales` the customer chose on the site's Translation tab. **The Zinn® Translate plugin
    publishes exactly this list** when it is connected to a Zinn Digital® plan — it asks when it
    connects and then hourly, keeps the answer, and never asks during a page load.

    A separate read from `getSiteTranslation` on purpose: that payload counts every translation the site
    has to report per-language progress, and this one is asked hourly by every connected site, so it
    answers from one row.

    ⛔ **An empty list means publish none** — never "all". A site with no Site Translation answers `200`
    with `state: disabled` and an empty list rather than a `403`, so the plugin can tell "publish
    nothing" apart from "could not ask"; nothing paid for is returned here. Requires `sites.view`, the
    same scope as the bundle.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteTranslationServed
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteTranslationServed]:
    """The languages this site publishes, for the site itself to follow.

     The `served_locales` the customer chose on the site's Translation tab. **The Zinn® Translate plugin
    publishes exactly this list** when it is connected to a Zinn Digital® plan — it asks when it
    connects and then hourly, keeps the answer, and never asks during a page load.

    A separate read from `getSiteTranslation` on purpose: that payload counts every translation the site
    has to report per-language progress, and this one is asked hourly by every connected site, so it
    answers from one row.

    ⛔ **An empty list means publish none** — never "all". A site with no Site Translation answers `200`
    with `state: disabled` and an empty list rather than a `403`, so the plugin can tell "publish
    nothing" apart from "could not ask"; nothing paid for is returned here. Requires `sites.view`, the
    same scope as the bundle.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteTranslationServed]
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
) -> Error | SiteTranslationServed | None:
    """The languages this site publishes, for the site itself to follow.

     The `served_locales` the customer chose on the site's Translation tab. **The Zinn® Translate plugin
    publishes exactly this list** when it is connected to a Zinn Digital® plan — it asks when it
    connects and then hourly, keeps the answer, and never asks during a page load.

    A separate read from `getSiteTranslation` on purpose: that payload counts every translation the site
    has to report per-language progress, and this one is asked hourly by every connected site, so it
    answers from one row.

    ⛔ **An empty list means publish none** — never "all". A site with no Site Translation answers `200`
    with `state: disabled` and an empty list rather than a `403`, so the plugin can tell "publish
    nothing" apart from "could not ask"; nothing paid for is returned here. Requires `sites.view`, the
    same scope as the bundle.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteTranslationServed
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
