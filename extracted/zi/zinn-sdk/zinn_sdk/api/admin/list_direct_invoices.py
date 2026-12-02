from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_direct_invoices_response_200 import ListDirectInvoicesResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    status: str | Unset = UNSET,
    email: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["status"] = status

    params["email"] = email

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/billing/direct-invoices",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListDirectInvoicesResponse200 | None:
    if response.status_code == 200:
        response_200 = ListDirectInvoicesResponse200.from_dict(response.json())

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
) -> Response[Error | ListDirectInvoicesResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    status: str | Unset = UNSET,
    email: str | Unset = UNSET,
) -> Response[Error | ListDirectInvoicesResponse200]:
    """Invoices we raised against anyone, customer or not (staff).

     Every bill a staff member addressed to a named person or company, newest first — the consultancy day
    somebody asked for, the migration we ran for a prospect, the sponsorship a company owes. Requires
    staff + `billing.entitlement.manage`.

    This is the OTHER case from `/v1/admin/billing/adhoc-charges`. An ad-hoc charge is a line on an
    existing customer's next invoice and needs an `org_id` before it can exist; a direct invoice is
    addressed to somebody who may have no account here at all, and the account is created only if and
    when they pay.

    `outstanding_minor` and `overdue_minor` are keyed **per currency**, because adding minor units
    across currencies produces a figure that is not money in any of them.

    ⛔ `pay_token` and `pay_url` are absent from every row here and returned only on a single read. A
    list is the thing that gets logged, cached and pasted into a support ticket, and every row of it
    would be a live payment capability.

    Args:
        status (str | Unset):
        email (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListDirectInvoicesResponse200]
    """

    kwargs = _get_kwargs(
        status=status,
        email=email,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    status: str | Unset = UNSET,
    email: str | Unset = UNSET,
) -> Error | ListDirectInvoicesResponse200 | None:
    """Invoices we raised against anyone, customer or not (staff).

     Every bill a staff member addressed to a named person or company, newest first — the consultancy day
    somebody asked for, the migration we ran for a prospect, the sponsorship a company owes. Requires
    staff + `billing.entitlement.manage`.

    This is the OTHER case from `/v1/admin/billing/adhoc-charges`. An ad-hoc charge is a line on an
    existing customer's next invoice and needs an `org_id` before it can exist; a direct invoice is
    addressed to somebody who may have no account here at all, and the account is created only if and
    when they pay.

    `outstanding_minor` and `overdue_minor` are keyed **per currency**, because adding minor units
    across currencies produces a figure that is not money in any of them.

    ⛔ `pay_token` and `pay_url` are absent from every row here and returned only on a single read. A
    list is the thing that gets logged, cached and pasted into a support ticket, and every row of it
    would be a live payment capability.

    Args:
        status (str | Unset):
        email (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListDirectInvoicesResponse200
    """

    return sync_detailed(
        client=client,
        status=status,
        email=email,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    status: str | Unset = UNSET,
    email: str | Unset = UNSET,
) -> Response[Error | ListDirectInvoicesResponse200]:
    """Invoices we raised against anyone, customer or not (staff).

     Every bill a staff member addressed to a named person or company, newest first — the consultancy day
    somebody asked for, the migration we ran for a prospect, the sponsorship a company owes. Requires
    staff + `billing.entitlement.manage`.

    This is the OTHER case from `/v1/admin/billing/adhoc-charges`. An ad-hoc charge is a line on an
    existing customer's next invoice and needs an `org_id` before it can exist; a direct invoice is
    addressed to somebody who may have no account here at all, and the account is created only if and
    when they pay.

    `outstanding_minor` and `overdue_minor` are keyed **per currency**, because adding minor units
    across currencies produces a figure that is not money in any of them.

    ⛔ `pay_token` and `pay_url` are absent from every row here and returned only on a single read. A
    list is the thing that gets logged, cached and pasted into a support ticket, and every row of it
    would be a live payment capability.

    Args:
        status (str | Unset):
        email (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListDirectInvoicesResponse200]
    """

    kwargs = _get_kwargs(
        status=status,
        email=email,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    status: str | Unset = UNSET,
    email: str | Unset = UNSET,
) -> Error | ListDirectInvoicesResponse200 | None:
    """Invoices we raised against anyone, customer or not (staff).

     Every bill a staff member addressed to a named person or company, newest first — the consultancy day
    somebody asked for, the migration we ran for a prospect, the sponsorship a company owes. Requires
    staff + `billing.entitlement.manage`.

    This is the OTHER case from `/v1/admin/billing/adhoc-charges`. An ad-hoc charge is a line on an
    existing customer's next invoice and needs an `org_id` before it can exist; a direct invoice is
    addressed to somebody who may have no account here at all, and the account is created only if and
    when they pay.

    `outstanding_minor` and `overdue_minor` are keyed **per currency**, because adding minor units
    across currencies produces a figure that is not money in any of them.

    ⛔ `pay_token` and `pay_url` are absent from every row here and returned only on a single read. A
    list is the thing that gets logged, cached and pasted into a support ticket, and every row of it
    would be a live payment capability.

    Args:
        status (str | Unset):
        email (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListDirectInvoicesResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            status=status,
            email=email,
        )
    ).parsed
