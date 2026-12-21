from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_payment_hold_status_response_200 import GetPaymentHoldStatusResponse200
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
        "url": "/v1/billing/payment-hold",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GetPaymentHoldStatusResponse200 | None:
    if response.status_code == 200:
        response_200 = GetPaymentHoldStatusResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | GetPaymentHoldStatusResponse200]:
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
) -> Response[Error | GetPaymentHoldStatusResponse200]:
    """Whether card and PayPal payments are paused for the organization.

     `held` is `true` while card and PayPal checkout is paused for the organization after unusual payment
    activity (five or more declined attempts in 24 hours, or a staff hold). While it is `true` those
    rails are refused `429` (`refusal.commerce.orgPaymentsHeld`); wallet credit and crypto stay open.
    The dashboard shows a notice with a link to open a support ticket explaining what happened; only
    staff lift the pause. Requires `billing.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetPaymentHoldStatusResponse200]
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
) -> Error | GetPaymentHoldStatusResponse200 | None:
    """Whether card and PayPal payments are paused for the organization.

     `held` is `true` while card and PayPal checkout is paused for the organization after unusual payment
    activity (five or more declined attempts in 24 hours, or a staff hold). While it is `true` those
    rails are refused `429` (`refusal.commerce.orgPaymentsHeld`); wallet credit and crypto stay open.
    The dashboard shows a notice with a link to open a support ticket explaining what happened; only
    staff lift the pause. Requires `billing.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetPaymentHoldStatusResponse200
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | GetPaymentHoldStatusResponse200]:
    """Whether card and PayPal payments are paused for the organization.

     `held` is `true` while card and PayPal checkout is paused for the organization after unusual payment
    activity (five or more declined attempts in 24 hours, or a staff hold). While it is `true` those
    rails are refused `429` (`refusal.commerce.orgPaymentsHeld`); wallet credit and crypto stay open.
    The dashboard shows a notice with a link to open a support ticket explaining what happened; only
    staff lift the pause. Requires `billing.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetPaymentHoldStatusResponse200]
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
) -> Error | GetPaymentHoldStatusResponse200 | None:
    """Whether card and PayPal payments are paused for the organization.

     `held` is `true` while card and PayPal checkout is paused for the organization after unusual payment
    activity (five or more declined attempts in 24 hours, or a staff hold). While it is `true` those
    rails are refused `429` (`refusal.commerce.orgPaymentsHeld`); wallet credit and crypto stay open.
    The dashboard shows a notice with a link to open a support ticket explaining what happened; only
    staff lift the pause. Requires `billing.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetPaymentHoldStatusResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
        )
    ).parsed
