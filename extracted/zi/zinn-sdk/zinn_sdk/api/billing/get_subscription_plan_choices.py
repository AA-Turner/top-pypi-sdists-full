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
    subscription_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/subscriptions/{subscription_id}/plan".format(
            subscription_id=quote(str(subscription_id), safe=""),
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
    subscription_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SitePlanChoices]:
    """List the plans this subscription could move to, priced.

     The upgrade/downgrade ladder for a subscription the customer already holds — every purchasable plan
    on the same product line (and, for a subscription on a retired line, on the line that replaced it —
    `wordpress`/`fleet_enterprise` → `mainstream`), priced in their own currency and term, each carrying
    a prorated quote and each refusal already applied.

    ⚖️ **It exists because a customer asked for it and could not find it.** He bought a 50-site plan and
    wanted more slots; the only thing he could find was the buy flow, which would have sold him a
    **second** subscription rather than a bigger one. `getSitePlanChoices` performs the identical read —
    but it is addressed by a **site**, and a customer who has bought slots and not filled any of them
    has none, so that endpoint was not merely hard to find but unaddressable.

    ⭐ On a subscription that entitles at least one site whose platform a plan change can act on, this is
    `getSitePlanChoices` for that site, verbatim — same service, same refusals, same schema — so the two
    screens can never disagree about what is for sale. Where it entitles none, the package-type refusals
    (`no_package_type`, `unknown_package_type`, `platform_mismatch`, `different_target`) cannot arise,
    because every one of them is a statement about a site's placement.

    ⛔ `blocked_reason` and `reason` are **stable codes, never prose** — the localised sentence is the
    client's, in 58 languages. Every money figure is an integer in minor units, and `total_minor` and
    `credit_minor` are two fields rather than one signed number, because a screen that renders a
    negative total as a charge is a screen that took money for a refund.

    `coverage` names the sites drawing on the plan and the slot arithmetic around them, so an upgrade
    can say what it will move before the customer commits. Its `slots_total` and `slots_free` are
    **nullable and null is not zero**: a plan stating no allowance is a different fact from one
    entitling nothing, and `slots_unlimited` is the third state.

    `404` for a subscription in another tenant as well as for one that does not exist — a `403` would
    confirm that an id belongs to somebody. Requires `billing.view`: this is a price list for the
    customer's own subscription, and support needs to see it to answer *"what would an upgrade cost"*.

    Args:
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SitePlanChoices]
    """

    kwargs = _get_kwargs(
        subscription_id=subscription_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    subscription_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SitePlanChoices | None:
    """List the plans this subscription could move to, priced.

     The upgrade/downgrade ladder for a subscription the customer already holds — every purchasable plan
    on the same product line (and, for a subscription on a retired line, on the line that replaced it —
    `wordpress`/`fleet_enterprise` → `mainstream`), priced in their own currency and term, each carrying
    a prorated quote and each refusal already applied.

    ⚖️ **It exists because a customer asked for it and could not find it.** He bought a 50-site plan and
    wanted more slots; the only thing he could find was the buy flow, which would have sold him a
    **second** subscription rather than a bigger one. `getSitePlanChoices` performs the identical read —
    but it is addressed by a **site**, and a customer who has bought slots and not filled any of them
    has none, so that endpoint was not merely hard to find but unaddressable.

    ⭐ On a subscription that entitles at least one site whose platform a plan change can act on, this is
    `getSitePlanChoices` for that site, verbatim — same service, same refusals, same schema — so the two
    screens can never disagree about what is for sale. Where it entitles none, the package-type refusals
    (`no_package_type`, `unknown_package_type`, `platform_mismatch`, `different_target`) cannot arise,
    because every one of them is a statement about a site's placement.

    ⛔ `blocked_reason` and `reason` are **stable codes, never prose** — the localised sentence is the
    client's, in 58 languages. Every money figure is an integer in minor units, and `total_minor` and
    `credit_minor` are two fields rather than one signed number, because a screen that renders a
    negative total as a charge is a screen that took money for a refund.

    `coverage` names the sites drawing on the plan and the slot arithmetic around them, so an upgrade
    can say what it will move before the customer commits. Its `slots_total` and `slots_free` are
    **nullable and null is not zero**: a plan stating no allowance is a different fact from one
    entitling nothing, and `slots_unlimited` is the third state.

    `404` for a subscription in another tenant as well as for one that does not exist — a `403` would
    confirm that an id belongs to somebody. Requires `billing.view`: this is a price list for the
    customer's own subscription, and support needs to see it to answer *"what would an upgrade cost"*.

    Args:
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SitePlanChoices
    """

    return sync_detailed(
        subscription_id=subscription_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    subscription_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SitePlanChoices]:
    """List the plans this subscription could move to, priced.

     The upgrade/downgrade ladder for a subscription the customer already holds — every purchasable plan
    on the same product line (and, for a subscription on a retired line, on the line that replaced it —
    `wordpress`/`fleet_enterprise` → `mainstream`), priced in their own currency and term, each carrying
    a prorated quote and each refusal already applied.

    ⚖️ **It exists because a customer asked for it and could not find it.** He bought a 50-site plan and
    wanted more slots; the only thing he could find was the buy flow, which would have sold him a
    **second** subscription rather than a bigger one. `getSitePlanChoices` performs the identical read —
    but it is addressed by a **site**, and a customer who has bought slots and not filled any of them
    has none, so that endpoint was not merely hard to find but unaddressable.

    ⭐ On a subscription that entitles at least one site whose platform a plan change can act on, this is
    `getSitePlanChoices` for that site, verbatim — same service, same refusals, same schema — so the two
    screens can never disagree about what is for sale. Where it entitles none, the package-type refusals
    (`no_package_type`, `unknown_package_type`, `platform_mismatch`, `different_target`) cannot arise,
    because every one of them is a statement about a site's placement.

    ⛔ `blocked_reason` and `reason` are **stable codes, never prose** — the localised sentence is the
    client's, in 58 languages. Every money figure is an integer in minor units, and `total_minor` and
    `credit_minor` are two fields rather than one signed number, because a screen that renders a
    negative total as a charge is a screen that took money for a refund.

    `coverage` names the sites drawing on the plan and the slot arithmetic around them, so an upgrade
    can say what it will move before the customer commits. Its `slots_total` and `slots_free` are
    **nullable and null is not zero**: a plan stating no allowance is a different fact from one
    entitling nothing, and `slots_unlimited` is the third state.

    `404` for a subscription in another tenant as well as for one that does not exist — a `403` would
    confirm that an id belongs to somebody. Requires `billing.view`: this is a price list for the
    customer's own subscription, and support needs to see it to answer *"what would an upgrade cost"*.

    Args:
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SitePlanChoices]
    """

    kwargs = _get_kwargs(
        subscription_id=subscription_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    subscription_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SitePlanChoices | None:
    """List the plans this subscription could move to, priced.

     The upgrade/downgrade ladder for a subscription the customer already holds — every purchasable plan
    on the same product line (and, for a subscription on a retired line, on the line that replaced it —
    `wordpress`/`fleet_enterprise` → `mainstream`), priced in their own currency and term, each carrying
    a prorated quote and each refusal already applied.

    ⚖️ **It exists because a customer asked for it and could not find it.** He bought a 50-site plan and
    wanted more slots; the only thing he could find was the buy flow, which would have sold him a
    **second** subscription rather than a bigger one. `getSitePlanChoices` performs the identical read —
    but it is addressed by a **site**, and a customer who has bought slots and not filled any of them
    has none, so that endpoint was not merely hard to find but unaddressable.

    ⭐ On a subscription that entitles at least one site whose platform a plan change can act on, this is
    `getSitePlanChoices` for that site, verbatim — same service, same refusals, same schema — so the two
    screens can never disagree about what is for sale. Where it entitles none, the package-type refusals
    (`no_package_type`, `unknown_package_type`, `platform_mismatch`, `different_target`) cannot arise,
    because every one of them is a statement about a site's placement.

    ⛔ `blocked_reason` and `reason` are **stable codes, never prose** — the localised sentence is the
    client's, in 58 languages. Every money figure is an integer in minor units, and `total_minor` and
    `credit_minor` are two fields rather than one signed number, because a screen that renders a
    negative total as a charge is a screen that took money for a refund.

    `coverage` names the sites drawing on the plan and the slot arithmetic around them, so an upgrade
    can say what it will move before the customer commits. Its `slots_total` and `slots_free` are
    **nullable and null is not zero**: a plan stating no allowance is a different fact from one
    entitling nothing, and `slots_unlimited` is the third state.

    `404` for a subscription in another tenant as well as for one that does not exist — a `403` would
    confirm that an id belongs to somebody. Requires `billing.view`: this is a price list for the
    customer's own subscription, and support needs to see it to answer *"what would an upgrade cost"*.

    Args:
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SitePlanChoices
    """

    return (
        await asyncio_detailed(
            subscription_id=subscription_id,
            client=client,
        )
    ).parsed
