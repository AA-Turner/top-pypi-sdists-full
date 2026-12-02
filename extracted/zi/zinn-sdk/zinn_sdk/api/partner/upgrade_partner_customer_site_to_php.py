from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_stack_upgrade import SiteStackUpgrade
from ...models.site_stack_upgrade_request import SiteStackUpgradeRequest
from ...types import UNSET, Response, Unset


def _get_kwargs(
    external_id: str,
    site_id: UUID,
    *,
    body: SiteStackUpgradeRequest | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/partner/customers/{external_id}/sites/{site_id}/upgrade-to-php".format(
            external_id=quote(str(external_id), safe=""),
            site_id=quote(str(site_id), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteStackUpgrade | None:
    if response.status_code == 200:
        response_200 = SiteStackUpgrade.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteStackUpgrade]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    external_id: str,
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteStackUpgradeRequest | Unset = UNSET,
) -> Response[Error | SiteStackUpgrade]:
    """Upgrade your customer's static HTML site to PHP hosting, in place.

     The partner door to `upgradeSiteToPhp`. A static HTML site becomes a PHP site IN PLACE, with no
    downtime (owner brief, queue Q111). On our servers every site's web server already runs PHP, so
    nothing is copied, re-placed or re-pointed: the site's stack becomes `php`, its PHP version the
    plan's default (or `php_version`, when the plan offers it) and the PHP tuning follows in the next
    maintenance pass. `422` with `details[].code` `SITE_NOT_STATIC` (already PHP, WordPress or another
    stack), `SITE_NOT_ACTIVE` (still setting up), `STATIC_ON_EDGE_HOST` (published to an edge host that
    cannot run PHP: move it onto our servers first) or `PHP_VERSION_NOT_OFFERED`. Audited as
    `hosting.site.upgrade_to_php`. A site outside the customer's organization, or an unknown customer,
    is `404`. Requires `partner.domains`.

    Args:
        external_id (str):
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteStackUpgradeRequest | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteStackUpgrade]
    """

    kwargs = _get_kwargs(
        external_id=external_id,
        site_id=site_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    external_id: str,
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteStackUpgradeRequest | Unset = UNSET,
) -> Error | SiteStackUpgrade | None:
    """Upgrade your customer's static HTML site to PHP hosting, in place.

     The partner door to `upgradeSiteToPhp`. A static HTML site becomes a PHP site IN PLACE, with no
    downtime (owner brief, queue Q111). On our servers every site's web server already runs PHP, so
    nothing is copied, re-placed or re-pointed: the site's stack becomes `php`, its PHP version the
    plan's default (or `php_version`, when the plan offers it) and the PHP tuning follows in the next
    maintenance pass. `422` with `details[].code` `SITE_NOT_STATIC` (already PHP, WordPress or another
    stack), `SITE_NOT_ACTIVE` (still setting up), `STATIC_ON_EDGE_HOST` (published to an edge host that
    cannot run PHP: move it onto our servers first) or `PHP_VERSION_NOT_OFFERED`. Audited as
    `hosting.site.upgrade_to_php`. A site outside the customer's organization, or an unknown customer,
    is `404`. Requires `partner.domains`.

    Args:
        external_id (str):
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteStackUpgradeRequest | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteStackUpgrade
    """

    return sync_detailed(
        external_id=external_id,
        site_id=site_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    external_id: str,
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteStackUpgradeRequest | Unset = UNSET,
) -> Response[Error | SiteStackUpgrade]:
    """Upgrade your customer's static HTML site to PHP hosting, in place.

     The partner door to `upgradeSiteToPhp`. A static HTML site becomes a PHP site IN PLACE, with no
    downtime (owner brief, queue Q111). On our servers every site's web server already runs PHP, so
    nothing is copied, re-placed or re-pointed: the site's stack becomes `php`, its PHP version the
    plan's default (or `php_version`, when the plan offers it) and the PHP tuning follows in the next
    maintenance pass. `422` with `details[].code` `SITE_NOT_STATIC` (already PHP, WordPress or another
    stack), `SITE_NOT_ACTIVE` (still setting up), `STATIC_ON_EDGE_HOST` (published to an edge host that
    cannot run PHP: move it onto our servers first) or `PHP_VERSION_NOT_OFFERED`. Audited as
    `hosting.site.upgrade_to_php`. A site outside the customer's organization, or an unknown customer,
    is `404`. Requires `partner.domains`.

    Args:
        external_id (str):
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteStackUpgradeRequest | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteStackUpgrade]
    """

    kwargs = _get_kwargs(
        external_id=external_id,
        site_id=site_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    external_id: str,
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteStackUpgradeRequest | Unset = UNSET,
) -> Error | SiteStackUpgrade | None:
    """Upgrade your customer's static HTML site to PHP hosting, in place.

     The partner door to `upgradeSiteToPhp`. A static HTML site becomes a PHP site IN PLACE, with no
    downtime (owner brief, queue Q111). On our servers every site's web server already runs PHP, so
    nothing is copied, re-placed or re-pointed: the site's stack becomes `php`, its PHP version the
    plan's default (or `php_version`, when the plan offers it) and the PHP tuning follows in the next
    maintenance pass. `422` with `details[].code` `SITE_NOT_STATIC` (already PHP, WordPress or another
    stack), `SITE_NOT_ACTIVE` (still setting up), `STATIC_ON_EDGE_HOST` (published to an edge host that
    cannot run PHP: move it onto our servers first) or `PHP_VERSION_NOT_OFFERED`. Audited as
    `hosting.site.upgrade_to_php`. A site outside the customer's organization, or an unknown customer,
    is `404`. Requires `partner.domains`.

    Args:
        external_id (str):
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteStackUpgradeRequest | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteStackUpgrade
    """

    return (
        await asyncio_detailed(
            external_id=external_id,
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
