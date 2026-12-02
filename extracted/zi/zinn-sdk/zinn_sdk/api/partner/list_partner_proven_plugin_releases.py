from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.partner_proven_plugin_releases import PartnerProvenPluginReleases
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/partner/proven-plugin-releases",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PartnerProvenPluginReleases | None:
    if response.status_code == 200:
        response_200 = PartnerProvenPluginReleases.from_dict(response.json())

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
) -> Response[Error | PartnerProvenPluginReleases]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | PartnerProvenPluginReleases]:
    """The newest version of each of our free plugins that V2 has proven safe.

     For a partner platform (V1) that rolls our WordPress plugins out through its own checked updater:
    the newest version of each free plugin (`tranzly`, `page-builder-sandwich`, `zinn-chat`, `zinn-
    footprint`) that passed V2's checked update on the staff canary ring — at least one staff or test
    site KEPT it — and is not halted. A halted version is never listed; a plugin with no proven version
    is absent. `proven_at` is the time the first canary site kept it.

    `zip_url` is a download on our own API host that needs no credentials: it carries a signed, expiring
    grant (`exp`, `sig`) valid for at least seven days, and changes at most once a day. `sha256` is the
    SHA-256 of exactly the bytes at `zip_url` — check it before installing. Requires a partner key
    holding `partner.plugins`. Rate-limited.

    Free editions only, except for a FIRST-PARTY partner (our own V1 platform, programme `pbn-v1`): it
    also gets `tranzly-premium` and `page-builder-sandwich-premium` (`edition: licensed`), the licensed
    build of the same Freemius release at the same version as the proven free build. Those rows exist
    for our own staff product sites, which run the licensed builds. Their `zip_url` is NOT a bearer
    grant: it is `downloadPartnerLicensedPluginPackage`, which needs the same partner key. Halting the
    free version withdraws the licensed one too.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerProvenPluginReleases]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | PartnerProvenPluginReleases | None:
    """The newest version of each of our free plugins that V2 has proven safe.

     For a partner platform (V1) that rolls our WordPress plugins out through its own checked updater:
    the newest version of each free plugin (`tranzly`, `page-builder-sandwich`, `zinn-chat`, `zinn-
    footprint`) that passed V2's checked update on the staff canary ring — at least one staff or test
    site KEPT it — and is not halted. A halted version is never listed; a plugin with no proven version
    is absent. `proven_at` is the time the first canary site kept it.

    `zip_url` is a download on our own API host that needs no credentials: it carries a signed, expiring
    grant (`exp`, `sig`) valid for at least seven days, and changes at most once a day. `sha256` is the
    SHA-256 of exactly the bytes at `zip_url` — check it before installing. Requires a partner key
    holding `partner.plugins`. Rate-limited.

    Free editions only, except for a FIRST-PARTY partner (our own V1 platform, programme `pbn-v1`): it
    also gets `tranzly-premium` and `page-builder-sandwich-premium` (`edition: licensed`), the licensed
    build of the same Freemius release at the same version as the proven free build. Those rows exist
    for our own staff product sites, which run the licensed builds. Their `zip_url` is NOT a bearer
    grant: it is `downloadPartnerLicensedPluginPackage`, which needs the same partner key. Halting the
    free version withdraws the licensed one too.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerProvenPluginReleases
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | PartnerProvenPluginReleases]:
    """The newest version of each of our free plugins that V2 has proven safe.

     For a partner platform (V1) that rolls our WordPress plugins out through its own checked updater:
    the newest version of each free plugin (`tranzly`, `page-builder-sandwich`, `zinn-chat`, `zinn-
    footprint`) that passed V2's checked update on the staff canary ring — at least one staff or test
    site KEPT it — and is not halted. A halted version is never listed; a plugin with no proven version
    is absent. `proven_at` is the time the first canary site kept it.

    `zip_url` is a download on our own API host that needs no credentials: it carries a signed, expiring
    grant (`exp`, `sig`) valid for at least seven days, and changes at most once a day. `sha256` is the
    SHA-256 of exactly the bytes at `zip_url` — check it before installing. Requires a partner key
    holding `partner.plugins`. Rate-limited.

    Free editions only, except for a FIRST-PARTY partner (our own V1 platform, programme `pbn-v1`): it
    also gets `tranzly-premium` and `page-builder-sandwich-premium` (`edition: licensed`), the licensed
    build of the same Freemius release at the same version as the proven free build. Those rows exist
    for our own staff product sites, which run the licensed builds. Their `zip_url` is NOT a bearer
    grant: it is `downloadPartnerLicensedPluginPackage`, which needs the same partner key. Halting the
    free version withdraws the licensed one too.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerProvenPluginReleases]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | PartnerProvenPluginReleases | None:
    """The newest version of each of our free plugins that V2 has proven safe.

     For a partner platform (V1) that rolls our WordPress plugins out through its own checked updater:
    the newest version of each free plugin (`tranzly`, `page-builder-sandwich`, `zinn-chat`, `zinn-
    footprint`) that passed V2's checked update on the staff canary ring — at least one staff or test
    site KEPT it — and is not halted. A halted version is never listed; a plugin with no proven version
    is absent. `proven_at` is the time the first canary site kept it.

    `zip_url` is a download on our own API host that needs no credentials: it carries a signed, expiring
    grant (`exp`, `sig`) valid for at least seven days, and changes at most once a day. `sha256` is the
    SHA-256 of exactly the bytes at `zip_url` — check it before installing. Requires a partner key
    holding `partner.plugins`. Rate-limited.

    Free editions only, except for a FIRST-PARTY partner (our own V1 platform, programme `pbn-v1`): it
    also gets `tranzly-premium` and `page-builder-sandwich-premium` (`edition: licensed`), the licensed
    build of the same Freemius release at the same version as the proven free build. Those rows exist
    for our own staff product sites, which run the licensed builds. Their `zip_url` is NOT a bearer
    grant: it is `downloadPartnerLicensedPluginPackage`, which needs the same partner key. Halting the
    free version withdraws the licensed one too.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerProvenPluginReleases
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
