from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.free_transfer_guards_update import FreeTransferGuardsUpdate
from ...models.free_transfer_offer import FreeTransferOffer
from ...types import Response


def _get_kwargs(
    promo_id: UUID,
    *,
    body: FreeTransferGuardsUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/admin/domains/free-transfer-offers/{promo_id}".format(
            promo_id=quote(str(promo_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | FreeTransferOffer | None:
    if response.status_code == 200:
        response_200 = FreeTransferOffer.from_dict(response.json())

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
) -> Response[Error | FreeTransferOffer]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    promo_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: FreeTransferGuardsUpdate,
) -> Response[Error | FreeTransferOffer]:
    """Edit the free transfer-in offer's guards and stay term (staff).

     Changes only the fields sent. Requires `plans.edit` through a staff org and is audit-logged, with
    each changed field's before and after, in the same transaction as the change (§2.4). A field nobody
    changed writes no audit row.

    `null` on a bound, the allowance or the stay term removes that limit; an empty
    `transfer_ceiling_minor` removes the cost ceiling. A new stay term binds orders captured after the
    change only: each order line freezes the term it was sold under.

    ⛔ The offer's `active`, `automatic`, `code` and dates are not writable here (an unknown field is a
    422): switching the universal offer off is not a guard edit. Another promotion kind's id is a 404.

    Args:
        promo_id (UUID):
        body (FreeTransferGuardsUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | FreeTransferOffer]
    """

    kwargs = _get_kwargs(
        promo_id=promo_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    promo_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: FreeTransferGuardsUpdate,
) -> Error | FreeTransferOffer | None:
    """Edit the free transfer-in offer's guards and stay term (staff).

     Changes only the fields sent. Requires `plans.edit` through a staff org and is audit-logged, with
    each changed field's before and after, in the same transaction as the change (§2.4). A field nobody
    changed writes no audit row.

    `null` on a bound, the allowance or the stay term removes that limit; an empty
    `transfer_ceiling_minor` removes the cost ceiling. A new stay term binds orders captured after the
    change only: each order line freezes the term it was sold under.

    ⛔ The offer's `active`, `automatic`, `code` and dates are not writable here (an unknown field is a
    422): switching the universal offer off is not a guard edit. Another promotion kind's id is a 404.

    Args:
        promo_id (UUID):
        body (FreeTransferGuardsUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | FreeTransferOffer
    """

    return sync_detailed(
        promo_id=promo_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    promo_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: FreeTransferGuardsUpdate,
) -> Response[Error | FreeTransferOffer]:
    """Edit the free transfer-in offer's guards and stay term (staff).

     Changes only the fields sent. Requires `plans.edit` through a staff org and is audit-logged, with
    each changed field's before and after, in the same transaction as the change (§2.4). A field nobody
    changed writes no audit row.

    `null` on a bound, the allowance or the stay term removes that limit; an empty
    `transfer_ceiling_minor` removes the cost ceiling. A new stay term binds orders captured after the
    change only: each order line freezes the term it was sold under.

    ⛔ The offer's `active`, `automatic`, `code` and dates are not writable here (an unknown field is a
    422): switching the universal offer off is not a guard edit. Another promotion kind's id is a 404.

    Args:
        promo_id (UUID):
        body (FreeTransferGuardsUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | FreeTransferOffer]
    """

    kwargs = _get_kwargs(
        promo_id=promo_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    promo_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: FreeTransferGuardsUpdate,
) -> Error | FreeTransferOffer | None:
    """Edit the free transfer-in offer's guards and stay term (staff).

     Changes only the fields sent. Requires `plans.edit` through a staff org and is audit-logged, with
    each changed field's before and after, in the same transaction as the change (§2.4). A field nobody
    changed writes no audit row.

    `null` on a bound, the allowance or the stay term removes that limit; an empty
    `transfer_ceiling_minor` removes the cost ceiling. A new stay term binds orders captured after the
    change only: each order line freezes the term it was sold under.

    ⛔ The offer's `active`, `automatic`, `code` and dates are not writable here (an unknown field is a
    422): switching the universal offer off is not a guard edit. Another promotion kind's id is a 404.

    Args:
        promo_id (UUID):
        body (FreeTransferGuardsUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | FreeTransferOffer
    """

    return (
        await asyncio_detailed(
            promo_id=promo_id,
            client=client,
            body=body,
        )
    ).parsed
