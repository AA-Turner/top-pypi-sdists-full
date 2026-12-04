from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.plan_moves import PlanMoves
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
    product_line: str,
    locale: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params["product_line"] = product_line

    params["locale"] = locale

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/catalog/plan-moves",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | PlanMoves | None:
    if response.status_code == 200:
        response_200 = PlanMoves.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | PlanMoves]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    product_line: str,
    locale: str | Unset = UNSET,
) -> Response[Error | PlanMoves]:
    """For a product line I am already on, which plans can I move to?

     The ladder from the plan the organization currently holds on one product line — every purchasable
    tier on that line, marked `upgrade`, `downgrade` or `current`, priced in the organization's own
    currency and term.

    It exists because a customer already on a plan is not shopping: offering them the whole catalogue as
    fresh purchases, the tier they are on included, is what the buy screen must not do. A tier above
    theirs is an upgrade and a tier below is a downgrade, and only one of those can be refused by what
    the account already uses.

    `blocked_by` is empty when a move is offerable. It is populated only on a `downgrade`, and only with
    limits the account is **already over** — a smaller plan cannot be moved to while seven sites will
    not fit five slots. Limits that could not be measured are deliberately **not** reported as blockers:
    "no evidence" and "over the limit" are different facts, and rendering the first as the second
    refuses a legitimate downgrade because a stored sample went stale.

    Direction comes from the catalogue's own ordering, not from price — a promotional price or an annual
    term can invert the ladder, and a plan with no price in the caller's currency has no direction at
    all. Price is the tiebreak within one rung. From a plan that is no longer on sale, or onto another
    line, there is no shared ladder, so price decides.

    A RETIRED line with a successor still answers (`product_line=wordpress` or `fleet_enterprise`), and
    asking for the successor (`mainstream`) when the organization only holds a plan on a line it
    replaced returns that plan as `current`: its customers move onto the one WordPress line as a
    prorated change of the same subscription, not as a second purchase.

    `current: null` with an empty `moves` means the organization holds no plan on that line, so there is
    nothing to move from and the ordinary catalogue applies.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        product_line (str):  Example: footprint_free.
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PlanMoves]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        product_line=product_line,
        locale=locale,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    product_line: str,
    locale: str | Unset = UNSET,
) -> Error | PlanMoves | None:
    """For a product line I am already on, which plans can I move to?

     The ladder from the plan the organization currently holds on one product line — every purchasable
    tier on that line, marked `upgrade`, `downgrade` or `current`, priced in the organization's own
    currency and term.

    It exists because a customer already on a plan is not shopping: offering them the whole catalogue as
    fresh purchases, the tier they are on included, is what the buy screen must not do. A tier above
    theirs is an upgrade and a tier below is a downgrade, and only one of those can be refused by what
    the account already uses.

    `blocked_by` is empty when a move is offerable. It is populated only on a `downgrade`, and only with
    limits the account is **already over** — a smaller plan cannot be moved to while seven sites will
    not fit five slots. Limits that could not be measured are deliberately **not** reported as blockers:
    "no evidence" and "over the limit" are different facts, and rendering the first as the second
    refuses a legitimate downgrade because a stored sample went stale.

    Direction comes from the catalogue's own ordering, not from price — a promotional price or an annual
    term can invert the ladder, and a plan with no price in the caller's currency has no direction at
    all. Price is the tiebreak within one rung. From a plan that is no longer on sale, or onto another
    line, there is no shared ladder, so price decides.

    A RETIRED line with a successor still answers (`product_line=wordpress` or `fleet_enterprise`), and
    asking for the successor (`mainstream`) when the organization only holds a plan on a line it
    replaced returns that plan as `current`: its customers move onto the one WordPress line as a
    prorated change of the same subscription, not as a second purchase.

    `current: null` with an empty `moves` means the organization holds no plan on that line, so there is
    nothing to move from and the ordinary catalogue applies.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        product_line (str):  Example: footprint_free.
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PlanMoves
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
        product_line=product_line,
        locale=locale,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    product_line: str,
    locale: str | Unset = UNSET,
) -> Response[Error | PlanMoves]:
    """For a product line I am already on, which plans can I move to?

     The ladder from the plan the organization currently holds on one product line — every purchasable
    tier on that line, marked `upgrade`, `downgrade` or `current`, priced in the organization's own
    currency and term.

    It exists because a customer already on a plan is not shopping: offering them the whole catalogue as
    fresh purchases, the tier they are on included, is what the buy screen must not do. A tier above
    theirs is an upgrade and a tier below is a downgrade, and only one of those can be refused by what
    the account already uses.

    `blocked_by` is empty when a move is offerable. It is populated only on a `downgrade`, and only with
    limits the account is **already over** — a smaller plan cannot be moved to while seven sites will
    not fit five slots. Limits that could not be measured are deliberately **not** reported as blockers:
    "no evidence" and "over the limit" are different facts, and rendering the first as the second
    refuses a legitimate downgrade because a stored sample went stale.

    Direction comes from the catalogue's own ordering, not from price — a promotional price or an annual
    term can invert the ladder, and a plan with no price in the caller's currency has no direction at
    all. Price is the tiebreak within one rung. From a plan that is no longer on sale, or onto another
    line, there is no shared ladder, so price decides.

    A RETIRED line with a successor still answers (`product_line=wordpress` or `fleet_enterprise`), and
    asking for the successor (`mainstream`) when the organization only holds a plan on a line it
    replaced returns that plan as `current`: its customers move onto the one WordPress line as a
    prorated change of the same subscription, not as a second purchase.

    `current: null` with an empty `moves` means the organization holds no plan on that line, so there is
    nothing to move from and the ordinary catalogue applies.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        product_line (str):  Example: footprint_free.
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PlanMoves]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        product_line=product_line,
        locale=locale,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    product_line: str,
    locale: str | Unset = UNSET,
) -> Error | PlanMoves | None:
    """For a product line I am already on, which plans can I move to?

     The ladder from the plan the organization currently holds on one product line — every purchasable
    tier on that line, marked `upgrade`, `downgrade` or `current`, priced in the organization's own
    currency and term.

    It exists because a customer already on a plan is not shopping: offering them the whole catalogue as
    fresh purchases, the tier they are on included, is what the buy screen must not do. A tier above
    theirs is an upgrade and a tier below is a downgrade, and only one of those can be refused by what
    the account already uses.

    `blocked_by` is empty when a move is offerable. It is populated only on a `downgrade`, and only with
    limits the account is **already over** — a smaller plan cannot be moved to while seven sites will
    not fit five slots. Limits that could not be measured are deliberately **not** reported as blockers:
    "no evidence" and "over the limit" are different facts, and rendering the first as the second
    refuses a legitimate downgrade because a stored sample went stale.

    Direction comes from the catalogue's own ordering, not from price — a promotional price or an annual
    term can invert the ladder, and a plan with no price in the caller's currency has no direction at
    all. Price is the tiebreak within one rung. From a plan that is no longer on sale, or onto another
    line, there is no shared ladder, so price decides.

    A RETIRED line with a successor still answers (`product_line=wordpress` or `fleet_enterprise`), and
    asking for the successor (`mainstream`) when the organization only holds a plan on a line it
    replaced returns that plan as `current`: its customers move onto the one WordPress line as a
    prorated change of the same subscription, not as a second purchase.

    `current: null` with an empty `moves` means the organization holds no plan on that line, so there is
    nothing to move from and the ordinary catalogue applies.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        product_line (str):  Example: footprint_free.
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PlanMoves
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
            product_line=product_line,
            locale=locale,
        )
    ).parsed
