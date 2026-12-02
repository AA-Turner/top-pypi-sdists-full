from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_site_tag_first_party import AdsSiteTagFirstParty
from ...models.ads_site_tag_first_party_connect import AdsSiteTagFirstPartyConnect
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    tag_id: UUID,
    *,
    body: AdsSiteTagFirstPartyConnect,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/ads/site-tags/{tag_id}/first-party".format(
            tag_id=quote(str(tag_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdsSiteTagFirstParty | Error | None:
    if response.status_code == 200:
        response_200 = AdsSiteTagFirstParty.from_dict(response.json())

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AdsSiteTagFirstParty | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    tag_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdsSiteTagFirstPartyConnect,
) -> Response[AdsSiteTagFirstParty | Error]:
    """Deploy first-party tracking with the customer's own Cloudflare API token.

     Gated on `ads.manage`; audit-logged (`ads.first_party_connected`, zone and route only). The token
    (Zone Read, Workers Scripts Edit, Workers Routes Edit) is checked by using it: one Worker `zinn-
    ads-<id>` is uploaded to the account of the site's zone and routed on `<site_host>/ztag/*` only. It
    serves the site's universal script and passes Google's tag gateway through, so gtag.js loads same-
    origin. Google decides where hits go: outside Europe they use `<site_host>/ztag/` too; for visitors
    in Europe Google's library sends them to its regional endpoint, and it always sends a load-health
    probe and a session beacon straight to Google. Consent Mode v2 defaults are still set before any
    Google tag loads; before consent Google may send cookieless pings, and nothing is stored. No HTML,
    DNS or zone setting is changed. The token is kept only in Vault; sending a new one replaces it and
    destroys the old one. Refusals: `refusal.adsconnect.firstParty.*` (`badToken`, `tokenRejected`,
    `permissionMissing`, `zoneNotFound` 422; `rateLimited`, `unavailable`, `vaultUnavailable` 503).

    Args:
        tag_id (UUID):
        body (AdsSiteTagFirstPartyConnect):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsSiteTagFirstParty | Error]
    """

    kwargs = _get_kwargs(
        tag_id=tag_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    tag_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdsSiteTagFirstPartyConnect,
) -> AdsSiteTagFirstParty | Error | None:
    """Deploy first-party tracking with the customer's own Cloudflare API token.

     Gated on `ads.manage`; audit-logged (`ads.first_party_connected`, zone and route only). The token
    (Zone Read, Workers Scripts Edit, Workers Routes Edit) is checked by using it: one Worker `zinn-
    ads-<id>` is uploaded to the account of the site's zone and routed on `<site_host>/ztag/*` only. It
    serves the site's universal script and passes Google's tag gateway through, so gtag.js loads same-
    origin. Google decides where hits go: outside Europe they use `<site_host>/ztag/` too; for visitors
    in Europe Google's library sends them to its regional endpoint, and it always sends a load-health
    probe and a session beacon straight to Google. Consent Mode v2 defaults are still set before any
    Google tag loads; before consent Google may send cookieless pings, and nothing is stored. No HTML,
    DNS or zone setting is changed. The token is kept only in Vault; sending a new one replaces it and
    destroys the old one. Refusals: `refusal.adsconnect.firstParty.*` (`badToken`, `tokenRejected`,
    `permissionMissing`, `zoneNotFound` 422; `rateLimited`, `unavailable`, `vaultUnavailable` 503).

    Args:
        tag_id (UUID):
        body (AdsSiteTagFirstPartyConnect):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsSiteTagFirstParty | Error
    """

    return sync_detailed(
        tag_id=tag_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    tag_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdsSiteTagFirstPartyConnect,
) -> Response[AdsSiteTagFirstParty | Error]:
    """Deploy first-party tracking with the customer's own Cloudflare API token.

     Gated on `ads.manage`; audit-logged (`ads.first_party_connected`, zone and route only). The token
    (Zone Read, Workers Scripts Edit, Workers Routes Edit) is checked by using it: one Worker `zinn-
    ads-<id>` is uploaded to the account of the site's zone and routed on `<site_host>/ztag/*` only. It
    serves the site's universal script and passes Google's tag gateway through, so gtag.js loads same-
    origin. Google decides where hits go: outside Europe they use `<site_host>/ztag/` too; for visitors
    in Europe Google's library sends them to its regional endpoint, and it always sends a load-health
    probe and a session beacon straight to Google. Consent Mode v2 defaults are still set before any
    Google tag loads; before consent Google may send cookieless pings, and nothing is stored. No HTML,
    DNS or zone setting is changed. The token is kept only in Vault; sending a new one replaces it and
    destroys the old one. Refusals: `refusal.adsconnect.firstParty.*` (`badToken`, `tokenRejected`,
    `permissionMissing`, `zoneNotFound` 422; `rateLimited`, `unavailable`, `vaultUnavailable` 503).

    Args:
        tag_id (UUID):
        body (AdsSiteTagFirstPartyConnect):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsSiteTagFirstParty | Error]
    """

    kwargs = _get_kwargs(
        tag_id=tag_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    tag_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdsSiteTagFirstPartyConnect,
) -> AdsSiteTagFirstParty | Error | None:
    """Deploy first-party tracking with the customer's own Cloudflare API token.

     Gated on `ads.manage`; audit-logged (`ads.first_party_connected`, zone and route only). The token
    (Zone Read, Workers Scripts Edit, Workers Routes Edit) is checked by using it: one Worker `zinn-
    ads-<id>` is uploaded to the account of the site's zone and routed on `<site_host>/ztag/*` only. It
    serves the site's universal script and passes Google's tag gateway through, so gtag.js loads same-
    origin. Google decides where hits go: outside Europe they use `<site_host>/ztag/` too; for visitors
    in Europe Google's library sends them to its regional endpoint, and it always sends a load-health
    probe and a session beacon straight to Google. Consent Mode v2 defaults are still set before any
    Google tag loads; before consent Google may send cookieless pings, and nothing is stored. No HTML,
    DNS or zone setting is changed. The token is kept only in Vault; sending a new one replaces it and
    destroys the old one. Refusals: `refusal.adsconnect.firstParty.*` (`badToken`, `tokenRejected`,
    `permissionMissing`, `zoneNotFound` 422; `rateLimited`, `unavailable`, `vaultUnavailable` 503).

    Args:
        tag_id (UUID):
        body (AdsSiteTagFirstPartyConnect):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsSiteTagFirstParty | Error
    """

    return (
        await asyncio_detailed(
            tag_id=tag_id,
            client=client,
            body=body,
        )
    ).parsed
