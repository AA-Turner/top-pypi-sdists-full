from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.time_bill_now import TimeBillNow
from ...models.time_billing_run import TimeBillingRun
from ...types import Response


def _get_kwargs(
    *,
    body: TimeBillNow,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/agency/time/billing-runs",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | TimeBillingRun | None:
    if response.status_code == 201:
        response_201 = TimeBillingRun.from_dict(response.json())

        return response_201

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


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | TimeBillingRun]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: TimeBillNow,
) -> Response[Error | TimeBillingRun]:
    """Bill now — turn unbilled time into a draft invoice.

     The owner's *"as well as sending on demand invoices"*. Claims the client's unbilled, priced work,
    hands it to the agency invoicing suite as a **draft**, and records what came back.

    ⛔ The entries are claimed in a committed transaction **before** the invoicing suite is called, so no
    other trigger can select them while the call is in flight. The idempotency key handed to the suite
    is derived from the sorted entry ids rather than minted, so a retry after a crash is given back the
    invoice that already exists instead of raising a second one for the same hours.

    `reconcile_state` is `ok` only when the invoice's total for these lines equals our own exact
    arithmetic. `mismatch` means do not send it.

    Args:
        body (TimeBillNow):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TimeBillingRun]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: TimeBillNow,
) -> Error | TimeBillingRun | None:
    """Bill now — turn unbilled time into a draft invoice.

     The owner's *"as well as sending on demand invoices"*. Claims the client's unbilled, priced work,
    hands it to the agency invoicing suite as a **draft**, and records what came back.

    ⛔ The entries are claimed in a committed transaction **before** the invoicing suite is called, so no
    other trigger can select them while the call is in flight. The idempotency key handed to the suite
    is derived from the sorted entry ids rather than minted, so a retry after a crash is given back the
    invoice that already exists instead of raising a second one for the same hours.

    `reconcile_state` is `ok` only when the invoice's total for these lines equals our own exact
    arithmetic. `mismatch` means do not send it.

    Args:
        body (TimeBillNow):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TimeBillingRun
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: TimeBillNow,
) -> Response[Error | TimeBillingRun]:
    """Bill now — turn unbilled time into a draft invoice.

     The owner's *"as well as sending on demand invoices"*. Claims the client's unbilled, priced work,
    hands it to the agency invoicing suite as a **draft**, and records what came back.

    ⛔ The entries are claimed in a committed transaction **before** the invoicing suite is called, so no
    other trigger can select them while the call is in flight. The idempotency key handed to the suite
    is derived from the sorted entry ids rather than minted, so a retry after a crash is given back the
    invoice that already exists instead of raising a second one for the same hours.

    `reconcile_state` is `ok` only when the invoice's total for these lines equals our own exact
    arithmetic. `mismatch` means do not send it.

    Args:
        body (TimeBillNow):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TimeBillingRun]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: TimeBillNow,
) -> Error | TimeBillingRun | None:
    """Bill now — turn unbilled time into a draft invoice.

     The owner's *"as well as sending on demand invoices"*. Claims the client's unbilled, priced work,
    hands it to the agency invoicing suite as a **draft**, and records what came back.

    ⛔ The entries are claimed in a committed transaction **before** the invoicing suite is called, so no
    other trigger can select them while the call is in flight. The idempotency key handed to the suite
    is derived from the sorted entry ids rather than minted, so a retry after a crash is given back the
    invoice that already exists instead of raising a second one for the same hours.

    `reconcile_state` is `ok` only when the invoice's total for these lines equals our own exact
    arithmetic. `mismatch` means do not send it.

    Args:
        body (TimeBillNow):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TimeBillingRun
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
