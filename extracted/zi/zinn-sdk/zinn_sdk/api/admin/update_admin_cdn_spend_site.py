from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_cdn_spend_site_envelope import AdminCdnSpendSiteEnvelope
from ...models.admin_cdn_spend_site_update import AdminCdnSpendSiteUpdate
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: AdminCdnSpendSiteUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/admin/cdn-spend/sites/{site_id}".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminCdnSpendSiteEnvelope | Error | None:
    if response.status_code == 200:
        response_200 = AdminCdnSpendSiteEnvelope.from_dict(response.json())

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
) -> Response[AdminCdnSpendSiteEnvelope | Error]:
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
    body: AdminCdnSpendSiteUpdate,
) -> Response[AdminCdnSpendSiteEnvelope | Error]:
    """Set or clear one site's CDN cap or enforce override (staff, audit-logged).

     Requires `billing.entitlement.manage`. `null` clears an override (the site follows the policy cap
    and its vendor's switch again); the next pass re-evaluates the site. Audit action
    `cdn_spend.site_override` on the site's org. `404` for a site with no meter row. `422` for a
    `cap_override_micros` or `enforce_override: true` on a house site (an internal org or a child of
    one): house sites have no CDN allowance (docs/1302).

    Args:
        site_id (UUID):
        body (AdminCdnSpendSiteUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminCdnSpendSiteEnvelope | Error]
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
    body: AdminCdnSpendSiteUpdate,
) -> AdminCdnSpendSiteEnvelope | Error | None:
    """Set or clear one site's CDN cap or enforce override (staff, audit-logged).

     Requires `billing.entitlement.manage`. `null` clears an override (the site follows the policy cap
    and its vendor's switch again); the next pass re-evaluates the site. Audit action
    `cdn_spend.site_override` on the site's org. `404` for a site with no meter row. `422` for a
    `cap_override_micros` or `enforce_override: true` on a house site (an internal org or a child of
    one): house sites have no CDN allowance (docs/1302).

    Args:
        site_id (UUID):
        body (AdminCdnSpendSiteUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminCdnSpendSiteEnvelope | Error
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
    body: AdminCdnSpendSiteUpdate,
) -> Response[AdminCdnSpendSiteEnvelope | Error]:
    """Set or clear one site's CDN cap or enforce override (staff, audit-logged).

     Requires `billing.entitlement.manage`. `null` clears an override (the site follows the policy cap
    and its vendor's switch again); the next pass re-evaluates the site. Audit action
    `cdn_spend.site_override` on the site's org. `404` for a site with no meter row. `422` for a
    `cap_override_micros` or `enforce_override: true` on a house site (an internal org or a child of
    one): house sites have no CDN allowance (docs/1302).

    Args:
        site_id (UUID):
        body (AdminCdnSpendSiteUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminCdnSpendSiteEnvelope | Error]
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
    body: AdminCdnSpendSiteUpdate,
) -> AdminCdnSpendSiteEnvelope | Error | None:
    """Set or clear one site's CDN cap or enforce override (staff, audit-logged).

     Requires `billing.entitlement.manage`. `null` clears an override (the site follows the policy cap
    and its vendor's switch again); the next pass re-evaluates the site. Audit action
    `cdn_spend.site_override` on the site's org. `404` for a site with no meter row. `422` for a
    `cap_override_micros` or `enforce_override: true` on a house site (an internal org or a child of
    one): house sites have no CDN allowance (docs/1302).

    Args:
        site_id (UUID):
        body (AdminCdnSpendSiteUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminCdnSpendSiteEnvelope | Error
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
