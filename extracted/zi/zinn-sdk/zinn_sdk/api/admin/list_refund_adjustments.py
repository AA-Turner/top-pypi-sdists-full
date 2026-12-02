from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_refund_adjustments_response_200 import ListRefundAdjustmentsResponse200
from ...models.list_refund_adjustments_state import ListRefundAdjustmentsState
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    state: ListRefundAdjustmentsState | Unset = ListRefundAdjustmentsState.HELD,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_state: str | Unset = UNSET
    if not isinstance(state, Unset):
        json_state = state.value

    params["state"] = json_state

    params["cursor"] = cursor

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/refund-adjustments",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListRefundAdjustmentsResponse200 | None:
    if response.status_code == 200:
        response_200 = ListRefundAdjustmentsResponse200.from_dict(response.json())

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
) -> Response[Error | ListRefundAdjustmentsResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    state: ListRefundAdjustmentsState | Unset = ListRefundAdjustmentsState.HELD,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[Error | ListRefundAdjustmentsResponse200]:
    """Refund and chargeback adjustments to customers' paid-up periods (staff).

     Every refund or lost chargeback the platform has seen (our own refunds, and Stripe `charge.refunded`
    / `charge.dispute.closed` and PayPal `PAYMENT.CAPTURE.REFUNDED|REVERSED` /
    `PAYMENT.SALE.REFUNDED|REVERSED` webhooks) and what it did to the plan the money bought (s1014 L22,
    owner V1 ruling 2026-09-17, docs/1066 §6). Held rows first by default: a refund the platform could
    not apply by itself (a partial refund of a mixed order, an unknown payment, a PayPal-billed plan it
    would end). Requires staff + `billing.payment.manage`. While any row is held the operator alert
    `billing.refund-adjustments-held` is open.

    Args:
        state (ListRefundAdjustmentsState | Unset):  Default: ListRefundAdjustmentsState.HELD.
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListRefundAdjustmentsResponse200]
    """

    kwargs = _get_kwargs(
        state=state,
        cursor=cursor,
        limit=limit,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    state: ListRefundAdjustmentsState | Unset = ListRefundAdjustmentsState.HELD,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Error | ListRefundAdjustmentsResponse200 | None:
    """Refund and chargeback adjustments to customers' paid-up periods (staff).

     Every refund or lost chargeback the platform has seen (our own refunds, and Stripe `charge.refunded`
    / `charge.dispute.closed` and PayPal `PAYMENT.CAPTURE.REFUNDED|REVERSED` /
    `PAYMENT.SALE.REFUNDED|REVERSED` webhooks) and what it did to the plan the money bought (s1014 L22,
    owner V1 ruling 2026-09-17, docs/1066 §6). Held rows first by default: a refund the platform could
    not apply by itself (a partial refund of a mixed order, an unknown payment, a PayPal-billed plan it
    would end). Requires staff + `billing.payment.manage`. While any row is held the operator alert
    `billing.refund-adjustments-held` is open.

    Args:
        state (ListRefundAdjustmentsState | Unset):  Default: ListRefundAdjustmentsState.HELD.
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListRefundAdjustmentsResponse200
    """

    return sync_detailed(
        client=client,
        state=state,
        cursor=cursor,
        limit=limit,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    state: ListRefundAdjustmentsState | Unset = ListRefundAdjustmentsState.HELD,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[Error | ListRefundAdjustmentsResponse200]:
    """Refund and chargeback adjustments to customers' paid-up periods (staff).

     Every refund or lost chargeback the platform has seen (our own refunds, and Stripe `charge.refunded`
    / `charge.dispute.closed` and PayPal `PAYMENT.CAPTURE.REFUNDED|REVERSED` /
    `PAYMENT.SALE.REFUNDED|REVERSED` webhooks) and what it did to the plan the money bought (s1014 L22,
    owner V1 ruling 2026-09-17, docs/1066 §6). Held rows first by default: a refund the platform could
    not apply by itself (a partial refund of a mixed order, an unknown payment, a PayPal-billed plan it
    would end). Requires staff + `billing.payment.manage`. While any row is held the operator alert
    `billing.refund-adjustments-held` is open.

    Args:
        state (ListRefundAdjustmentsState | Unset):  Default: ListRefundAdjustmentsState.HELD.
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListRefundAdjustmentsResponse200]
    """

    kwargs = _get_kwargs(
        state=state,
        cursor=cursor,
        limit=limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    state: ListRefundAdjustmentsState | Unset = ListRefundAdjustmentsState.HELD,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Error | ListRefundAdjustmentsResponse200 | None:
    """Refund and chargeback adjustments to customers' paid-up periods (staff).

     Every refund or lost chargeback the platform has seen (our own refunds, and Stripe `charge.refunded`
    / `charge.dispute.closed` and PayPal `PAYMENT.CAPTURE.REFUNDED|REVERSED` /
    `PAYMENT.SALE.REFUNDED|REVERSED` webhooks) and what it did to the plan the money bought (s1014 L22,
    owner V1 ruling 2026-09-17, docs/1066 §6). Held rows first by default: a refund the platform could
    not apply by itself (a partial refund of a mixed order, an unknown payment, a PayPal-billed plan it
    would end). Requires staff + `billing.payment.manage`. While any row is held the operator alert
    `billing.refund-adjustments-held` is open.

    Args:
        state (ListRefundAdjustmentsState | Unset):  Default: ListRefundAdjustmentsState.HELD.
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListRefundAdjustmentsResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            state=state,
            cursor=cursor,
            limit=limit,
        )
    ).parsed
