from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.dismiss_refund_adjustment_body import DismissRefundAdjustmentBody
from ...models.dismiss_refund_adjustment_response_200 import DismissRefundAdjustmentResponse200
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    adjustment_id: UUID,
    *,
    body: DismissRefundAdjustmentBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/refund-adjustments/{adjustment_id}/dismiss".format(
            adjustment_id=quote(str(adjustment_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> DismissRefundAdjustmentResponse200 | Error | None:
    if response.status_code == 200:
        response_200 = DismissRefundAdjustmentResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())

        return response_400

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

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
) -> Response[DismissRefundAdjustmentResponse200 | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    adjustment_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: DismissRefundAdjustmentBody,
) -> Response[DismissRefundAdjustmentResponse200 | Error]:
    """Leave the plan as it is for a held refund (staff, audited).

     A note saying why is required. Requires staff + `billing.refund`; audited as
    `billing.refund_adjust.dismiss`.

    Args:
        adjustment_id (UUID):
        body (DismissRefundAdjustmentBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DismissRefundAdjustmentResponse200 | Error]
    """

    kwargs = _get_kwargs(
        adjustment_id=adjustment_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    adjustment_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: DismissRefundAdjustmentBody,
) -> DismissRefundAdjustmentResponse200 | Error | None:
    """Leave the plan as it is for a held refund (staff, audited).

     A note saying why is required. Requires staff + `billing.refund`; audited as
    `billing.refund_adjust.dismiss`.

    Args:
        adjustment_id (UUID):
        body (DismissRefundAdjustmentBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DismissRefundAdjustmentResponse200 | Error
    """

    return sync_detailed(
        adjustment_id=adjustment_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    adjustment_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: DismissRefundAdjustmentBody,
) -> Response[DismissRefundAdjustmentResponse200 | Error]:
    """Leave the plan as it is for a held refund (staff, audited).

     A note saying why is required. Requires staff + `billing.refund`; audited as
    `billing.refund_adjust.dismiss`.

    Args:
        adjustment_id (UUID):
        body (DismissRefundAdjustmentBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DismissRefundAdjustmentResponse200 | Error]
    """

    kwargs = _get_kwargs(
        adjustment_id=adjustment_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    adjustment_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: DismissRefundAdjustmentBody,
) -> DismissRefundAdjustmentResponse200 | Error | None:
    """Leave the plan as it is for a held refund (staff, audited).

     A note saying why is required. Requires staff + `billing.refund`; audited as
    `billing.refund_adjust.dismiss`.

    Args:
        adjustment_id (UUID):
        body (DismissRefundAdjustmentBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DismissRefundAdjustmentResponse200 | Error
    """

    return (
        await asyncio_detailed(
            adjustment_id=adjustment_id,
            client=client,
            body=body,
        )
    ).parsed
