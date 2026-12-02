from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.payment_preferences import PaymentPreferences
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/billing/payment-preferences",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PaymentPreferences | None:
    if response.status_code == 200:
        response_200 = PaymentPreferences.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | PaymentPreferences]:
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
) -> Response[Error | PaymentPreferences]:
    """How this account intends to pay.

     The crypto election, the nominated primary/backup, and the two derived answers a billing screen must
    not compute for itself: whether the account can be charged unattended at all, and whether its backup
    could actually catch the primary's decline.

    ⛔ Deliberately **not** part of `GET/PUT /v1/billing/profile`, even though it reads and writes the
    same row. That endpoint is a documented **full replace**, so folding the crypto election into it
    would mean a customer correcting a typo in their billing address silently switched their account off
    crypto — surfacing a month later as an unpaid invoice, with nothing in between to notice it.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PaymentPreferences]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Error | PaymentPreferences | None:
    """How this account intends to pay.

     The crypto election, the nominated primary/backup, and the two derived answers a billing screen must
    not compute for itself: whether the account can be charged unattended at all, and whether its backup
    could actually catch the primary's decline.

    ⛔ Deliberately **not** part of `GET/PUT /v1/billing/profile`, even though it reads and writes the
    same row. That endpoint is a documented **full replace**, so folding the crypto election into it
    would mean a customer correcting a typo in their billing address silently switched their account off
    crypto — surfacing a month later as an unpaid invoice, with nothing in between to notice it.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PaymentPreferences
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | PaymentPreferences]:
    """How this account intends to pay.

     The crypto election, the nominated primary/backup, and the two derived answers a billing screen must
    not compute for itself: whether the account can be charged unattended at all, and whether its backup
    could actually catch the primary's decline.

    ⛔ Deliberately **not** part of `GET/PUT /v1/billing/profile`, even though it reads and writes the
    same row. That endpoint is a documented **full replace**, so folding the crypto election into it
    would mean a customer correcting a typo in their billing address silently switched their account off
    crypto — surfacing a month later as an unpaid invoice, with nothing in between to notice it.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PaymentPreferences]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Error | PaymentPreferences | None:
    """How this account intends to pay.

     The crypto election, the nominated primary/backup, and the two derived answers a billing screen must
    not compute for itself: whether the account can be charged unattended at all, and whether its backup
    could actually catch the primary's decline.

    ⛔ Deliberately **not** part of `GET/PUT /v1/billing/profile`, even though it reads and writes the
    same row. That endpoint is a documented **full replace**, so folding the crypto election into it
    would mean a customer correcting a typo in their billing address silently switched their account off
    crypto — surfacing a month later as an unpaid invoice, with nothing in between to notice it.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PaymentPreferences
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
        )
    ).parsed
