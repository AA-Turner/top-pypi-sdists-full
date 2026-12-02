from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.inbound_mail_quarantine import InboundMailQuarantine
from ...models.list_inbound_mail_quarantine_outcome import ListInboundMailQuarantineOutcome
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    outcome: ListInboundMailQuarantineOutcome | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_outcome: str | Unset = UNSET
    if not isinstance(outcome, Unset):
        json_outcome = outcome.value

    params["outcome"] = json_outcome

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/inbound-mail",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | InboundMailQuarantine | None:
    if response.status_code == 200:
        response_200 = InboundMailQuarantine.from_dict(response.json())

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
) -> Response[Error | InboundMailQuarantine]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    outcome: ListInboundMailQuarantineOutcome | Unset = UNSET,
) -> Response[Error | InboundMailQuarantine]:
    """Inbound support mail awaiting a staff decision.

     Every inbound message the mail provider accepted for us that could not be matched to a ticket, plus
    a summary of inbound delivery health. Staff only (`tickets.manage`).

    ⚖️ Owner ruling 2026-09-08: an unroutable inbound message is **counted and quarantined for staff**,
    never discarded. Before this the sender was bounced a sentence and the message was dropped, so a
    genuine customer whose mail client mangled the `In-Reply-To` header was lost with no ticket, no
    metric and no alert.

    ⭐ `summary.recovered_by_reconcile` counts replies the provider accepted and the `email.received`
    webhook never delivered — measured at 3 of 4 on 2026-09-08. It is an alarm, not a score: a rising
    number means the delivery path is degrading.

    Args:
        outcome (ListInboundMailQuarantineOutcome | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | InboundMailQuarantine]
    """

    kwargs = _get_kwargs(
        outcome=outcome,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    outcome: ListInboundMailQuarantineOutcome | Unset = UNSET,
) -> Error | InboundMailQuarantine | None:
    """Inbound support mail awaiting a staff decision.

     Every inbound message the mail provider accepted for us that could not be matched to a ticket, plus
    a summary of inbound delivery health. Staff only (`tickets.manage`).

    ⚖️ Owner ruling 2026-09-08: an unroutable inbound message is **counted and quarantined for staff**,
    never discarded. Before this the sender was bounced a sentence and the message was dropped, so a
    genuine customer whose mail client mangled the `In-Reply-To` header was lost with no ticket, no
    metric and no alert.

    ⭐ `summary.recovered_by_reconcile` counts replies the provider accepted and the `email.received`
    webhook never delivered — measured at 3 of 4 on 2026-09-08. It is an alarm, not a score: a rising
    number means the delivery path is degrading.

    Args:
        outcome (ListInboundMailQuarantineOutcome | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | InboundMailQuarantine
    """

    return sync_detailed(
        client=client,
        outcome=outcome,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    outcome: ListInboundMailQuarantineOutcome | Unset = UNSET,
) -> Response[Error | InboundMailQuarantine]:
    """Inbound support mail awaiting a staff decision.

     Every inbound message the mail provider accepted for us that could not be matched to a ticket, plus
    a summary of inbound delivery health. Staff only (`tickets.manage`).

    ⚖️ Owner ruling 2026-09-08: an unroutable inbound message is **counted and quarantined for staff**,
    never discarded. Before this the sender was bounced a sentence and the message was dropped, so a
    genuine customer whose mail client mangled the `In-Reply-To` header was lost with no ticket, no
    metric and no alert.

    ⭐ `summary.recovered_by_reconcile` counts replies the provider accepted and the `email.received`
    webhook never delivered — measured at 3 of 4 on 2026-09-08. It is an alarm, not a score: a rising
    number means the delivery path is degrading.

    Args:
        outcome (ListInboundMailQuarantineOutcome | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | InboundMailQuarantine]
    """

    kwargs = _get_kwargs(
        outcome=outcome,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    outcome: ListInboundMailQuarantineOutcome | Unset = UNSET,
) -> Error | InboundMailQuarantine | None:
    """Inbound support mail awaiting a staff decision.

     Every inbound message the mail provider accepted for us that could not be matched to a ticket, plus
    a summary of inbound delivery health. Staff only (`tickets.manage`).

    ⚖️ Owner ruling 2026-09-08: an unroutable inbound message is **counted and quarantined for staff**,
    never discarded. Before this the sender was bounced a sentence and the message was dropped, so a
    genuine customer whose mail client mangled the `In-Reply-To` header was lost with no ticket, no
    metric and no alert.

    ⭐ `summary.recovered_by_reconcile` counts replies the provider accepted and the `email.received`
    webhook never delivered — measured at 3 of 4 on 2026-09-08. It is an alarm, not a score: a rising
    number means the delivery path is degrading.

    Args:
        outcome (ListInboundMailQuarantineOutcome | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | InboundMailQuarantine
    """

    return (
        await asyncio_detailed(
            client=client,
            outcome=outcome,
        )
    ).parsed
