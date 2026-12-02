from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_time_billing_runs_status import ListTimeBillingRunsStatus
from ...models.time_billing_run_page import TimeBillingRunPage
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    client_id: UUID | Unset = UNSET,
    status: ListTimeBillingRunsStatus | Unset = UNSET,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_client_id: str | Unset = UNSET
    if not isinstance(client_id, Unset):
        json_client_id = str(client_id)
    params["client_id"] = json_client_id

    json_status: str | Unset = UNSET
    if not isinstance(status, Unset):
        json_status = status.value

    params["status"] = json_status

    params["limit"] = limit

    params["cursor"] = cursor

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/agency/time/billing-runs",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | TimeBillingRunPage | None:
    if response.status_code == 200:
        response_200 = TimeBillingRunPage.from_dict(response.json())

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
) -> Response[Error | TimeBillingRunPage]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    client_id: UUID | Unset = UNSET,
    status: ListTimeBillingRunsStatus | Unset = UNSET,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
) -> Response[Error | TimeBillingRunPage]:
    """Billing history — what has been billed, and what it consumed.

     `actual` is derived from the time entries themselves rather than read off the run's stored columns,
    so a divergence between what was sent to the invoicing suite and what the rows now say is visible on
    the screen instead of theoretical.

    Args:
        client_id (UUID | Unset):
        status (ListTimeBillingRunsStatus | Unset):
        limit (int | Unset):  Default: 50.
        cursor (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TimeBillingRunPage]
    """

    kwargs = _get_kwargs(
        client_id=client_id,
        status=status,
        limit=limit,
        cursor=cursor,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    client_id: UUID | Unset = UNSET,
    status: ListTimeBillingRunsStatus | Unset = UNSET,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
) -> Error | TimeBillingRunPage | None:
    """Billing history — what has been billed, and what it consumed.

     `actual` is derived from the time entries themselves rather than read off the run's stored columns,
    so a divergence between what was sent to the invoicing suite and what the rows now say is visible on
    the screen instead of theoretical.

    Args:
        client_id (UUID | Unset):
        status (ListTimeBillingRunsStatus | Unset):
        limit (int | Unset):  Default: 50.
        cursor (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TimeBillingRunPage
    """

    return sync_detailed(
        client=client,
        client_id=client_id,
        status=status,
        limit=limit,
        cursor=cursor,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    client_id: UUID | Unset = UNSET,
    status: ListTimeBillingRunsStatus | Unset = UNSET,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
) -> Response[Error | TimeBillingRunPage]:
    """Billing history — what has been billed, and what it consumed.

     `actual` is derived from the time entries themselves rather than read off the run's stored columns,
    so a divergence between what was sent to the invoicing suite and what the rows now say is visible on
    the screen instead of theoretical.

    Args:
        client_id (UUID | Unset):
        status (ListTimeBillingRunsStatus | Unset):
        limit (int | Unset):  Default: 50.
        cursor (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TimeBillingRunPage]
    """

    kwargs = _get_kwargs(
        client_id=client_id,
        status=status,
        limit=limit,
        cursor=cursor,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    client_id: UUID | Unset = UNSET,
    status: ListTimeBillingRunsStatus | Unset = UNSET,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
) -> Error | TimeBillingRunPage | None:
    """Billing history — what has been billed, and what it consumed.

     `actual` is derived from the time entries themselves rather than read off the run's stored columns,
    so a divergence between what was sent to the invoicing suite and what the rows now say is visible on
    the screen instead of theoretical.

    Args:
        client_id (UUID | Unset):
        status (ListTimeBillingRunsStatus | Unset):
        limit (int | Unset):  Default: 50.
        cursor (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TimeBillingRunPage
    """

    return (
        await asyncio_detailed(
            client=client,
            client_id=client_id,
            status=status,
            limit=limit,
            cursor=cursor,
        )
    ).parsed
