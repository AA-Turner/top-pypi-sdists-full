from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_plan_choices import SitePlanChoices
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/plan".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SitePlanChoices | None:
    if response.status_code == 200:
        response_200 = SitePlanChoices.from_dict(response.json())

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SitePlanChoices]:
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
) -> Response[Error | SitePlanChoices]:
    """List the plans a site could move to, priced.

     Every catalogue plan this site could move onto, each already scored against the site, each priced
    with a prorated quote, and each refusal already applied. A customer who outgrew their package
    previously had no path at all: the adapter's `resize()` deliberately raises, pointing at a package-
    type change that nothing could perform.

    ⛔ `blocked_reason` and `reason` are **stable codes, never prose**. The engine never sends a sentence
    a customer reads, because it would be one language on every screen (§2.7); the localised text is the
    client's. `blocked_detail` carries the numbers behind `usage_exceeds` so the screen can say *which*
    limit and by how much. Every money figure is an integer in minor units (§2.8) — never a float, never
    a formatted string — and `total_minor` and `credit_minor` are two fields rather than one signed
    number, because a screen that renders a negative total as a charge is a screen that took money for a
    refund.

    Serves **our own fleet as well as the managed shared range** (#2271). On the fleet a plan names no
    vendor package template — the plan *is* its entitlement set, and applying it is a real `setquota` on
    a box we own — so `package_type` is an empty string there and the package-type refusals
    (`no_package_type`, `unknown_package_type`, `platform_mismatch`) cannot occur.

    `404` for a site whose platform has no plan to change, and **that set is narrower than "not managed
    shared"**: a **VPS** or **cloud server** is a machine we hand over where the billed unit is the
    machine (a resize belongs on the compute seam, and the platform itself refuses a cross-platform
    package-type change), and an **edge host** has no account at all. Also `404` for a site that is not
    the caller's. Requires `sites.view` **and** `billing.view`: this is a price list for the customer's
    own site, and support needs to see it to answer *"what would an upgrade cost"*.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SitePlanChoices]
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
) -> Error | SitePlanChoices | None:
    """List the plans a site could move to, priced.

     Every catalogue plan this site could move onto, each already scored against the site, each priced
    with a prorated quote, and each refusal already applied. A customer who outgrew their package
    previously had no path at all: the adapter's `resize()` deliberately raises, pointing at a package-
    type change that nothing could perform.

    ⛔ `blocked_reason` and `reason` are **stable codes, never prose**. The engine never sends a sentence
    a customer reads, because it would be one language on every screen (§2.7); the localised text is the
    client's. `blocked_detail` carries the numbers behind `usage_exceeds` so the screen can say *which*
    limit and by how much. Every money figure is an integer in minor units (§2.8) — never a float, never
    a formatted string — and `total_minor` and `credit_minor` are two fields rather than one signed
    number, because a screen that renders a negative total as a charge is a screen that took money for a
    refund.

    Serves **our own fleet as well as the managed shared range** (#2271). On the fleet a plan names no
    vendor package template — the plan *is* its entitlement set, and applying it is a real `setquota` on
    a box we own — so `package_type` is an empty string there and the package-type refusals
    (`no_package_type`, `unknown_package_type`, `platform_mismatch`) cannot occur.

    `404` for a site whose platform has no plan to change, and **that set is narrower than "not managed
    shared"**: a **VPS** or **cloud server** is a machine we hand over where the billed unit is the
    machine (a resize belongs on the compute seam, and the platform itself refuses a cross-platform
    package-type change), and an **edge host** has no account at all. Also `404` for a site that is not
    the caller's. Requires `sites.view` **and** `billing.view`: this is a price list for the customer's
    own site, and support needs to see it to answer *"what would an upgrade cost"*.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SitePlanChoices
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SitePlanChoices]:
    """List the plans a site could move to, priced.

     Every catalogue plan this site could move onto, each already scored against the site, each priced
    with a prorated quote, and each refusal already applied. A customer who outgrew their package
    previously had no path at all: the adapter's `resize()` deliberately raises, pointing at a package-
    type change that nothing could perform.

    ⛔ `blocked_reason` and `reason` are **stable codes, never prose**. The engine never sends a sentence
    a customer reads, because it would be one language on every screen (§2.7); the localised text is the
    client's. `blocked_detail` carries the numbers behind `usage_exceeds` so the screen can say *which*
    limit and by how much. Every money figure is an integer in minor units (§2.8) — never a float, never
    a formatted string — and `total_minor` and `credit_minor` are two fields rather than one signed
    number, because a screen that renders a negative total as a charge is a screen that took money for a
    refund.

    Serves **our own fleet as well as the managed shared range** (#2271). On the fleet a plan names no
    vendor package template — the plan *is* its entitlement set, and applying it is a real `setquota` on
    a box we own — so `package_type` is an empty string there and the package-type refusals
    (`no_package_type`, `unknown_package_type`, `platform_mismatch`) cannot occur.

    `404` for a site whose platform has no plan to change, and **that set is narrower than "not managed
    shared"**: a **VPS** or **cloud server** is a machine we hand over where the billed unit is the
    machine (a resize belongs on the compute seam, and the platform itself refuses a cross-platform
    package-type change), and an **edge host** has no account at all. Also `404` for a site that is not
    the caller's. Requires `sites.view` **and** `billing.view`: this is a price list for the customer's
    own site, and support needs to see it to answer *"what would an upgrade cost"*.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SitePlanChoices]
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
) -> Error | SitePlanChoices | None:
    """List the plans a site could move to, priced.

     Every catalogue plan this site could move onto, each already scored against the site, each priced
    with a prorated quote, and each refusal already applied. A customer who outgrew their package
    previously had no path at all: the adapter's `resize()` deliberately raises, pointing at a package-
    type change that nothing could perform.

    ⛔ `blocked_reason` and `reason` are **stable codes, never prose**. The engine never sends a sentence
    a customer reads, because it would be one language on every screen (§2.7); the localised text is the
    client's. `blocked_detail` carries the numbers behind `usage_exceeds` so the screen can say *which*
    limit and by how much. Every money figure is an integer in minor units (§2.8) — never a float, never
    a formatted string — and `total_minor` and `credit_minor` are two fields rather than one signed
    number, because a screen that renders a negative total as a charge is a screen that took money for a
    refund.

    Serves **our own fleet as well as the managed shared range** (#2271). On the fleet a plan names no
    vendor package template — the plan *is* its entitlement set, and applying it is a real `setquota` on
    a box we own — so `package_type` is an empty string there and the package-type refusals
    (`no_package_type`, `unknown_package_type`, `platform_mismatch`) cannot occur.

    `404` for a site whose platform has no plan to change, and **that set is narrower than "not managed
    shared"**: a **VPS** or **cloud server** is a machine we hand over where the billed unit is the
    machine (a resize belongs on the compute seam, and the platform itself refuses a cross-platform
    package-type change), and an **edge host** has no account at all. Also `404` for a site that is not
    the caller's. Requires `sites.view` **and** `billing.view`: this is a price list for the customer's
    own site, and support needs to see it to answer *"what would an upgrade cost"*.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SitePlanChoices
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
