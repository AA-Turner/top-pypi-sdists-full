from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.payment_method import PaymentMethod
from ...models.payment_method_update import PaymentMethodUpdate
from ...types import Response


def _get_kwargs(
    payment_method_id: UUID,
    *,
    body: PaymentMethodUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/payment-methods/{payment_method_id}".format(
            payment_method_id=quote(str(payment_method_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | PaymentMethod | None:
    if response.status_code == 200:
        response_200 = PaymentMethod.from_dict(response.json())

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
) -> Response[Error | PaymentMethod]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    payment_method_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: PaymentMethodUpdate,
) -> Response[Error | PaymentMethod]:
    """Nominate a stored payment method as primary or backup.

     Sets the mandate's account-wide `role`, demoting whichever method held that slot. A method that is
    not usable (unconfirmed, revoked, or past its printed expiry) is rejected with 422 rather than
    silently accepted — the customer must not believe their renewals are covered when they are not.

    Nominating the current primary as backup (or the reverse) **swaps** them atomically, so the account
    is never left holding two of one slot and none of the other.

    Promoting a method that currently has **no role** demotes the outgoing primary to `backup` when —
    and only when — the backup slot is empty (owner ruling 2026-08-24, #3798). A backup the customer
    nominated deliberately is never overwritten; the outgoing primary simply loses its role, as before.
    Without this the account could end up with a primary and no fallback without being told, and the
    automatic backup-on-decline charge could not fire.

    ⛔ This operation described a field named `is_default` until 2026-08-25. No such field has existed
    since roles replaced it — the request schema has required `role` throughout — so the published
    description named a parameter no client could send (D13613).

    Args:
        payment_method_id (UUID):
        body (PaymentMethodUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PaymentMethod]
    """

    kwargs = _get_kwargs(
        payment_method_id=payment_method_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    payment_method_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: PaymentMethodUpdate,
) -> Error | PaymentMethod | None:
    """Nominate a stored payment method as primary or backup.

     Sets the mandate's account-wide `role`, demoting whichever method held that slot. A method that is
    not usable (unconfirmed, revoked, or past its printed expiry) is rejected with 422 rather than
    silently accepted — the customer must not believe their renewals are covered when they are not.

    Nominating the current primary as backup (or the reverse) **swaps** them atomically, so the account
    is never left holding two of one slot and none of the other.

    Promoting a method that currently has **no role** demotes the outgoing primary to `backup` when —
    and only when — the backup slot is empty (owner ruling 2026-08-24, #3798). A backup the customer
    nominated deliberately is never overwritten; the outgoing primary simply loses its role, as before.
    Without this the account could end up with a primary and no fallback without being told, and the
    automatic backup-on-decline charge could not fire.

    ⛔ This operation described a field named `is_default` until 2026-08-25. No such field has existed
    since roles replaced it — the request schema has required `role` throughout — so the published
    description named a parameter no client could send (D13613).

    Args:
        payment_method_id (UUID):
        body (PaymentMethodUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PaymentMethod
    """

    return sync_detailed(
        payment_method_id=payment_method_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    payment_method_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: PaymentMethodUpdate,
) -> Response[Error | PaymentMethod]:
    """Nominate a stored payment method as primary or backup.

     Sets the mandate's account-wide `role`, demoting whichever method held that slot. A method that is
    not usable (unconfirmed, revoked, or past its printed expiry) is rejected with 422 rather than
    silently accepted — the customer must not believe their renewals are covered when they are not.

    Nominating the current primary as backup (or the reverse) **swaps** them atomically, so the account
    is never left holding two of one slot and none of the other.

    Promoting a method that currently has **no role** demotes the outgoing primary to `backup` when —
    and only when — the backup slot is empty (owner ruling 2026-08-24, #3798). A backup the customer
    nominated deliberately is never overwritten; the outgoing primary simply loses its role, as before.
    Without this the account could end up with a primary and no fallback without being told, and the
    automatic backup-on-decline charge could not fire.

    ⛔ This operation described a field named `is_default` until 2026-08-25. No such field has existed
    since roles replaced it — the request schema has required `role` throughout — so the published
    description named a parameter no client could send (D13613).

    Args:
        payment_method_id (UUID):
        body (PaymentMethodUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PaymentMethod]
    """

    kwargs = _get_kwargs(
        payment_method_id=payment_method_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    payment_method_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: PaymentMethodUpdate,
) -> Error | PaymentMethod | None:
    """Nominate a stored payment method as primary or backup.

     Sets the mandate's account-wide `role`, demoting whichever method held that slot. A method that is
    not usable (unconfirmed, revoked, or past its printed expiry) is rejected with 422 rather than
    silently accepted — the customer must not believe their renewals are covered when they are not.

    Nominating the current primary as backup (or the reverse) **swaps** them atomically, so the account
    is never left holding two of one slot and none of the other.

    Promoting a method that currently has **no role** demotes the outgoing primary to `backup` when —
    and only when — the backup slot is empty (owner ruling 2026-08-24, #3798). A backup the customer
    nominated deliberately is never overwritten; the outgoing primary simply loses its role, as before.
    Without this the account could end up with a primary and no fallback without being told, and the
    automatic backup-on-decline charge could not fire.

    ⛔ This operation described a field named `is_default` until 2026-08-25. No such field has existed
    since roles replaced it — the request schema has required `role` throughout — so the published
    description named a parameter no client could send (D13613).

    Args:
        payment_method_id (UUID):
        body (PaymentMethodUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PaymentMethod
    """

    return (
        await asyncio_detailed(
            payment_method_id=payment_method_id,
            client=client,
            body=body,
        )
    ).parsed
