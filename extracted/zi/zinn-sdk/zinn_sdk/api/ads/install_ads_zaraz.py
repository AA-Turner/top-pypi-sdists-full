from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.install_ads_zaraz_body import InstallAdsZarazBody
from ...models.install_ads_zaraz_response_200 import InstallAdsZarazResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    connection_id: UUID,
    *,
    body: InstallAdsZarazBody | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/zaraz/connections/{connection_id}/install".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
        "params": params,
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | InstallAdsZarazResponse200 | None:
    if response.status_code == 200:
        response_200 = InstallAdsZarazResponse200.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | InstallAdsZarazResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: InstallAdsZarazBody | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | InstallAdsZarazResponse200]:
    """One-click install - write the tracking hub's tools, triggers and consent into the zone.

     za-132 (docs/1006 §110). Gated on `ads.manage`; audit action `ads.zaraz_install`. Reads the zone's
    whole Zaraz configuration, replaces only the `zinn_*` tools and triggers and our two consent
    purposes from the org's tracking hub (za-126), keeps everything else of the customer's, and writes
    it back (published when the zone uses the preview workflow). No site code. Networks Zaraz cannot run
    from a public id are listed in `skipped`. Refusals (422, `refusal.adsconnect.zarazSync.<code>` or
    `refusal.adsconnect.zaraz.<code>`): `hubEmpty`, `foreignSecrets` (the zone holds secret variables
    that a write could erase), `consentShape`, `tokenRejected`, `permissionMissing`, `zoneNotFound`,
    `rateLimited`, `unavailable` (Cloudflare answered 5xx), `unexpected` (our side failed, §2.57),
    `vaultUnavailable`.

    Args:
        connection_id (UUID):
        org_id (UUID | Unset):
        body (InstallAdsZarazBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | InstallAdsZarazResponse200]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        body=body,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: InstallAdsZarazBody | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Error | InstallAdsZarazResponse200 | None:
    """One-click install - write the tracking hub's tools, triggers and consent into the zone.

     za-132 (docs/1006 §110). Gated on `ads.manage`; audit action `ads.zaraz_install`. Reads the zone's
    whole Zaraz configuration, replaces only the `zinn_*` tools and triggers and our two consent
    purposes from the org's tracking hub (za-126), keeps everything else of the customer's, and writes
    it back (published when the zone uses the preview workflow). No site code. Networks Zaraz cannot run
    from a public id are listed in `skipped`. Refusals (422, `refusal.adsconnect.zarazSync.<code>` or
    `refusal.adsconnect.zaraz.<code>`): `hubEmpty`, `foreignSecrets` (the zone holds secret variables
    that a write could erase), `consentShape`, `tokenRejected`, `permissionMissing`, `zoneNotFound`,
    `rateLimited`, `unavailable` (Cloudflare answered 5xx), `unexpected` (our side failed, §2.57),
    `vaultUnavailable`.

    Args:
        connection_id (UUID):
        org_id (UUID | Unset):
        body (InstallAdsZarazBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | InstallAdsZarazResponse200
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: InstallAdsZarazBody | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | InstallAdsZarazResponse200]:
    """One-click install - write the tracking hub's tools, triggers and consent into the zone.

     za-132 (docs/1006 §110). Gated on `ads.manage`; audit action `ads.zaraz_install`. Reads the zone's
    whole Zaraz configuration, replaces only the `zinn_*` tools and triggers and our two consent
    purposes from the org's tracking hub (za-126), keeps everything else of the customer's, and writes
    it back (published when the zone uses the preview workflow). No site code. Networks Zaraz cannot run
    from a public id are listed in `skipped`. Refusals (422, `refusal.adsconnect.zarazSync.<code>` or
    `refusal.adsconnect.zaraz.<code>`): `hubEmpty`, `foreignSecrets` (the zone holds secret variables
    that a write could erase), `consentShape`, `tokenRejected`, `permissionMissing`, `zoneNotFound`,
    `rateLimited`, `unavailable` (Cloudflare answered 5xx), `unexpected` (our side failed, §2.57),
    `vaultUnavailable`.

    Args:
        connection_id (UUID):
        org_id (UUID | Unset):
        body (InstallAdsZarazBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | InstallAdsZarazResponse200]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        body=body,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: InstallAdsZarazBody | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Error | InstallAdsZarazResponse200 | None:
    """One-click install - write the tracking hub's tools, triggers and consent into the zone.

     za-132 (docs/1006 §110). Gated on `ads.manage`; audit action `ads.zaraz_install`. Reads the zone's
    whole Zaraz configuration, replaces only the `zinn_*` tools and triggers and our two consent
    purposes from the org's tracking hub (za-126), keeps everything else of the customer's, and writes
    it back (published when the zone uses the preview workflow). No site code. Networks Zaraz cannot run
    from a public id are listed in `skipped`. Refusals (422, `refusal.adsconnect.zarazSync.<code>` or
    `refusal.adsconnect.zaraz.<code>`): `hubEmpty`, `foreignSecrets` (the zone holds secret variables
    that a write could erase), `consentShape`, `tokenRejected`, `permissionMissing`, `zoneNotFound`,
    `rateLimited`, `unavailable` (Cloudflare answered 5xx), `unexpected` (our side failed, §2.57),
    `vaultUnavailable`.

    Args:
        connection_id (UUID):
        org_id (UUID | Unset):
        body (InstallAdsZarazBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | InstallAdsZarazResponse200
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
