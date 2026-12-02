from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.commission_rate import CommissionRate
from ...models.commission_rate_end import CommissionRateEnd
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    rate_id: UUID,
    *,
    body: CommissionRateEnd,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/admin/marketplace/commission-rates/{rate_id}".format(
            rate_id=quote(str(rate_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> CommissionRate | Error | None:
    if response.status_code == 200:
        response_200 = CommissionRate.from_dict(response.json())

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
) -> Response[CommissionRate | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    rate_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CommissionRateEnd,
) -> Response[CommissionRate | Error]:
    """End (or re-open) a commission rate (staff).

     `effective_to` is the **only** editable field, and there is no delete. A rate that has priced a sale
    is evidence: docs/78 §10.3 stores this row's id on every order it priced, so editing its percentage
    would rewrite history the ledger reconciles against, and deleting it would leave orders pointing at
    nothing.

    The sanctioned way to change a rate is to end the current row and add one starting the next day. Re-
    opening goes through the same overlap guard, because it can recreate the overlap the original write
    refused.

    An end date on the platform default that leaves today or tomorrow with no platform rate in force is
    refused with code `PLATFORM_GAP` (docs/78 §10.1): every marketplace sale would fail to price. End it
    on tomorrow or later, then add the successor.

    Args:
        rate_id (UUID):
        body (CommissionRateEnd): The only mutation a rate accepts. A rate that has priced a sale
            is evidence, so its percentage is never edited and it is never deleted.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CommissionRate | Error]
    """

    kwargs = _get_kwargs(
        rate_id=rate_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    rate_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CommissionRateEnd,
) -> CommissionRate | Error | None:
    """End (or re-open) a commission rate (staff).

     `effective_to` is the **only** editable field, and there is no delete. A rate that has priced a sale
    is evidence: docs/78 §10.3 stores this row's id on every order it priced, so editing its percentage
    would rewrite history the ledger reconciles against, and deleting it would leave orders pointing at
    nothing.

    The sanctioned way to change a rate is to end the current row and add one starting the next day. Re-
    opening goes through the same overlap guard, because it can recreate the overlap the original write
    refused.

    An end date on the platform default that leaves today or tomorrow with no platform rate in force is
    refused with code `PLATFORM_GAP` (docs/78 §10.1): every marketplace sale would fail to price. End it
    on tomorrow or later, then add the successor.

    Args:
        rate_id (UUID):
        body (CommissionRateEnd): The only mutation a rate accepts. A rate that has priced a sale
            is evidence, so its percentage is never edited and it is never deleted.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CommissionRate | Error
    """

    return sync_detailed(
        rate_id=rate_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    rate_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CommissionRateEnd,
) -> Response[CommissionRate | Error]:
    """End (or re-open) a commission rate (staff).

     `effective_to` is the **only** editable field, and there is no delete. A rate that has priced a sale
    is evidence: docs/78 §10.3 stores this row's id on every order it priced, so editing its percentage
    would rewrite history the ledger reconciles against, and deleting it would leave orders pointing at
    nothing.

    The sanctioned way to change a rate is to end the current row and add one starting the next day. Re-
    opening goes through the same overlap guard, because it can recreate the overlap the original write
    refused.

    An end date on the platform default that leaves today or tomorrow with no platform rate in force is
    refused with code `PLATFORM_GAP` (docs/78 §10.1): every marketplace sale would fail to price. End it
    on tomorrow or later, then add the successor.

    Args:
        rate_id (UUID):
        body (CommissionRateEnd): The only mutation a rate accepts. A rate that has priced a sale
            is evidence, so its percentage is never edited and it is never deleted.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CommissionRate | Error]
    """

    kwargs = _get_kwargs(
        rate_id=rate_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    rate_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CommissionRateEnd,
) -> CommissionRate | Error | None:
    """End (or re-open) a commission rate (staff).

     `effective_to` is the **only** editable field, and there is no delete. A rate that has priced a sale
    is evidence: docs/78 §10.3 stores this row's id on every order it priced, so editing its percentage
    would rewrite history the ledger reconciles against, and deleting it would leave orders pointing at
    nothing.

    The sanctioned way to change a rate is to end the current row and add one starting the next day. Re-
    opening goes through the same overlap guard, because it can recreate the overlap the original write
    refused.

    An end date on the platform default that leaves today or tomorrow with no platform rate in force is
    refused with code `PLATFORM_GAP` (docs/78 §10.1): every marketplace sale would fail to price. End it
    on tomorrow or later, then add the successor.

    Args:
        rate_id (UUID):
        body (CommissionRateEnd): The only mutation a rate accepts. A rate that has priced a sale
            is evidence, so its percentage is never edited and it is never deleted.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CommissionRate | Error
    """

    return (
        await asyncio_detailed(
            rate_id=rate_id,
            client=client,
            body=body,
        )
    ).parsed
