from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.set_site_cdn_profile_managed_body import SetSiteCdnProfileManagedBody
from ...models.site_cdn_profile import SiteCdnProfile
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: SetSiteCdnProfileManagedBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/sites/{site_id}/cdn/profile".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SiteCdnProfile | None:
    if response.status_code == 200:
        response_200 = SiteCdnProfile.from_dict(response.json())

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

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if response.status_code == 502:
        response_502 = Error.from_dict(response.json())

        return response_502

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteCdnProfile]:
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
    body: SetSiteCdnProfileManagedBody,
) -> Response[Error | SiteCdnProfile]:
    """Choose whether we keep the recommended CDN profile applied automatically.

     Turns the *keep this applied* toggle on or off for one site. With it **off** — the default, and what
    every existing site has — a setting changed at the provider is reported as drift and only a human
    puts it back. With it **on**, the `zinn-managed-cdn-profile` sweep re-applies the recommendation on
    a cadence.

    The default is off on purpose and it matters most for a customer on their **own** provider account:
    silently correcting a value they changed deliberately, inside an account they pay for, is not
    something to opt anybody into.

    Setting the toggle **does not apply anything**. Arming an automation and writing to a zone are
    different acts, so a customer switching it on to see what it does has not thereby had their edge
    rewritten — the sweep picks it up on its next pass, and anyone who wants it now uses the `POST`
    above. A site that is not served through our CDN is a `404`. Requires `hosting.cdn.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SetSiteCdnProfileManagedBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteCdnProfile]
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
    body: SetSiteCdnProfileManagedBody,
) -> Error | SiteCdnProfile | None:
    """Choose whether we keep the recommended CDN profile applied automatically.

     Turns the *keep this applied* toggle on or off for one site. With it **off** — the default, and what
    every existing site has — a setting changed at the provider is reported as drift and only a human
    puts it back. With it **on**, the `zinn-managed-cdn-profile` sweep re-applies the recommendation on
    a cadence.

    The default is off on purpose and it matters most for a customer on their **own** provider account:
    silently correcting a value they changed deliberately, inside an account they pay for, is not
    something to opt anybody into.

    Setting the toggle **does not apply anything**. Arming an automation and writing to a zone are
    different acts, so a customer switching it on to see what it does has not thereby had their edge
    rewritten — the sweep picks it up on its next pass, and anyone who wants it now uses the `POST`
    above. A site that is not served through our CDN is a `404`. Requires `hosting.cdn.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SetSiteCdnProfileManagedBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteCdnProfile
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
    body: SetSiteCdnProfileManagedBody,
) -> Response[Error | SiteCdnProfile]:
    """Choose whether we keep the recommended CDN profile applied automatically.

     Turns the *keep this applied* toggle on or off for one site. With it **off** — the default, and what
    every existing site has — a setting changed at the provider is reported as drift and only a human
    puts it back. With it **on**, the `zinn-managed-cdn-profile` sweep re-applies the recommendation on
    a cadence.

    The default is off on purpose and it matters most for a customer on their **own** provider account:
    silently correcting a value they changed deliberately, inside an account they pay for, is not
    something to opt anybody into.

    Setting the toggle **does not apply anything**. Arming an automation and writing to a zone are
    different acts, so a customer switching it on to see what it does has not thereby had their edge
    rewritten — the sweep picks it up on its next pass, and anyone who wants it now uses the `POST`
    above. A site that is not served through our CDN is a `404`. Requires `hosting.cdn.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SetSiteCdnProfileManagedBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteCdnProfile]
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
    body: SetSiteCdnProfileManagedBody,
) -> Error | SiteCdnProfile | None:
    """Choose whether we keep the recommended CDN profile applied automatically.

     Turns the *keep this applied* toggle on or off for one site. With it **off** — the default, and what
    every existing site has — a setting changed at the provider is reported as drift and only a human
    puts it back. With it **on**, the `zinn-managed-cdn-profile` sweep re-applies the recommendation on
    a cadence.

    The default is off on purpose and it matters most for a customer on their **own** provider account:
    silently correcting a value they changed deliberately, inside an account they pay for, is not
    something to opt anybody into.

    Setting the toggle **does not apply anything**. Arming an automation and writing to a zone are
    different acts, so a customer switching it on to see what it does has not thereby had their edge
    rewritten — the sweep picks it up on its next pass, and anyone who wants it now uses the `POST`
    above. A site that is not served through our CDN is a `404`. Requires `hosting.cdn.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SetSiteCdnProfileManagedBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteCdnProfile
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
