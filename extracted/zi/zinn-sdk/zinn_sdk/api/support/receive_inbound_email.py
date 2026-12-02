from http import HTTPStatus
from typing import Any, cast

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.inbound_email import InboundEmail
from ...models.inbound_email_held import InboundEmailHeld
from ...models.inbound_email_result import InboundEmailResult
from ...models.receive_inbound_email_x_zinn_replayed import ReceiveInboundEmailXZinnReplayed
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: InboundEmail,
    x_zinn_timestamp: str,
    x_zinn_signature: str,
    x_zinn_replayed: ReceiveInboundEmailXZinnReplayed | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    headers["X-Zinn-Timestamp"] = str(x_zinn_timestamp)

    headers["X-Zinn-Signature"] = str(x_zinn_signature)

    if not isinstance(x_zinn_replayed, Unset):
        headers["X-Zinn-Replayed"] = str(x_zinn_replayed)

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/webhooks/inbound-email",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | InboundEmailHeld | InboundEmailResult | None:
    if response.status_code == 200:

        def _parse_response_200(data: object) -> InboundEmailHeld | InboundEmailResult:
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                response_200_type_0 = InboundEmailResult.from_dict(data)

                return response_200_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            if not isinstance(data, dict):
                raise TypeError()
            response_200_type_1 = InboundEmailHeld.from_dict(data)

            return response_200_type_1

        response_200 = _parse_response_200(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = cast(Any, None)
        return response_400

    if response.status_code == 422:
        response_422 = cast(Any, None)
        return response_422

    if response.status_code == 503:
        response_503 = cast(Any, None)
        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Any | InboundEmailHeld | InboundEmailResult]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: InboundEmail,
    x_zinn_timestamp: str,
    x_zinn_signature: str,
    x_zinn_replayed: ReceiveInboundEmailXZinnReplayed | Unset = UNSET,
) -> Response[Any | InboundEmailHeld | InboundEmailResult]:
    """Ingest a customer's support reply from the mail edge.

     **Unauthenticated by design** — the caller is a Cloudflare Email Routing Worker with no Zinn®
    credential, so an HMAC over `"<timestamp>\\n<body>"` in `X-Zinn-Signature` *is* the authentication.
    The timestamp is inside the signed material and its skew is bounded, so a captured request cannot be
    replayed later.

    This is the inbound half of support email. Before it existed the platform sent notifications from an
    address that accepted mail and discarded it: a customer replied, nothing happened, and neither they
    nor the waiting staff member was told. The ticket is resolved from a **signed token inside the
    `Message-ID`** we set on the outbound notification — nothing in the body, the `From` address or any
    other header selects a tenant, because all of those are chosen by whoever sent the mail.

    Redelivery is the normal case, not the exception: email is at-least-once and a lost response
    guarantees a retry, so a message already filed answers `200` with `duplicate: true` rather than
    appending a second copy.

    ⛔ Unlike the gateway webhooks, a message that **cannot be routed is answered `422`**, not `200`. A
    2xx tells the Worker to accept the mail, and an accepted message that reaches no ticket is the exact
    defect this endpoint exists to remove; `422` makes the Worker reject it so the sender's own mail
    server bounces it back to the customer.

    Args:
        x_zinn_timestamp (str):
        x_zinn_signature (str):
        x_zinn_replayed (ReceiveInboundEmailXZinnReplayed | Unset):
        body (InboundEmail): One parsed inbound message, as the Email Routing Worker sends it.
            Deliberately small: every decision — which ticket, is the sender known, is this a
            duplicate — is made by the engine, so the Worker never needs to understand a ticket.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | InboundEmailHeld | InboundEmailResult]
    """

    kwargs = _get_kwargs(
        body=body,
        x_zinn_timestamp=x_zinn_timestamp,
        x_zinn_signature=x_zinn_signature,
        x_zinn_replayed=x_zinn_replayed,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: InboundEmail,
    x_zinn_timestamp: str,
    x_zinn_signature: str,
    x_zinn_replayed: ReceiveInboundEmailXZinnReplayed | Unset = UNSET,
) -> Any | InboundEmailHeld | InboundEmailResult | None:
    """Ingest a customer's support reply from the mail edge.

     **Unauthenticated by design** — the caller is a Cloudflare Email Routing Worker with no Zinn®
    credential, so an HMAC over `"<timestamp>\\n<body>"` in `X-Zinn-Signature` *is* the authentication.
    The timestamp is inside the signed material and its skew is bounded, so a captured request cannot be
    replayed later.

    This is the inbound half of support email. Before it existed the platform sent notifications from an
    address that accepted mail and discarded it: a customer replied, nothing happened, and neither they
    nor the waiting staff member was told. The ticket is resolved from a **signed token inside the
    `Message-ID`** we set on the outbound notification — nothing in the body, the `From` address or any
    other header selects a tenant, because all of those are chosen by whoever sent the mail.

    Redelivery is the normal case, not the exception: email is at-least-once and a lost response
    guarantees a retry, so a message already filed answers `200` with `duplicate: true` rather than
    appending a second copy.

    ⛔ Unlike the gateway webhooks, a message that **cannot be routed is answered `422`**, not `200`. A
    2xx tells the Worker to accept the mail, and an accepted message that reaches no ticket is the exact
    defect this endpoint exists to remove; `422` makes the Worker reject it so the sender's own mail
    server bounces it back to the customer.

    Args:
        x_zinn_timestamp (str):
        x_zinn_signature (str):
        x_zinn_replayed (ReceiveInboundEmailXZinnReplayed | Unset):
        body (InboundEmail): One parsed inbound message, as the Email Routing Worker sends it.
            Deliberately small: every decision — which ticket, is the sender known, is this a
            duplicate — is made by the engine, so the Worker never needs to understand a ticket.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | InboundEmailHeld | InboundEmailResult
    """

    return sync_detailed(
        client=client,
        body=body,
        x_zinn_timestamp=x_zinn_timestamp,
        x_zinn_signature=x_zinn_signature,
        x_zinn_replayed=x_zinn_replayed,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: InboundEmail,
    x_zinn_timestamp: str,
    x_zinn_signature: str,
    x_zinn_replayed: ReceiveInboundEmailXZinnReplayed | Unset = UNSET,
) -> Response[Any | InboundEmailHeld | InboundEmailResult]:
    """Ingest a customer's support reply from the mail edge.

     **Unauthenticated by design** — the caller is a Cloudflare Email Routing Worker with no Zinn®
    credential, so an HMAC over `"<timestamp>\\n<body>"` in `X-Zinn-Signature` *is* the authentication.
    The timestamp is inside the signed material and its skew is bounded, so a captured request cannot be
    replayed later.

    This is the inbound half of support email. Before it existed the platform sent notifications from an
    address that accepted mail and discarded it: a customer replied, nothing happened, and neither they
    nor the waiting staff member was told. The ticket is resolved from a **signed token inside the
    `Message-ID`** we set on the outbound notification — nothing in the body, the `From` address or any
    other header selects a tenant, because all of those are chosen by whoever sent the mail.

    Redelivery is the normal case, not the exception: email is at-least-once and a lost response
    guarantees a retry, so a message already filed answers `200` with `duplicate: true` rather than
    appending a second copy.

    ⛔ Unlike the gateway webhooks, a message that **cannot be routed is answered `422`**, not `200`. A
    2xx tells the Worker to accept the mail, and an accepted message that reaches no ticket is the exact
    defect this endpoint exists to remove; `422` makes the Worker reject it so the sender's own mail
    server bounces it back to the customer.

    Args:
        x_zinn_timestamp (str):
        x_zinn_signature (str):
        x_zinn_replayed (ReceiveInboundEmailXZinnReplayed | Unset):
        body (InboundEmail): One parsed inbound message, as the Email Routing Worker sends it.
            Deliberately small: every decision — which ticket, is the sender known, is this a
            duplicate — is made by the engine, so the Worker never needs to understand a ticket.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | InboundEmailHeld | InboundEmailResult]
    """

    kwargs = _get_kwargs(
        body=body,
        x_zinn_timestamp=x_zinn_timestamp,
        x_zinn_signature=x_zinn_signature,
        x_zinn_replayed=x_zinn_replayed,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: InboundEmail,
    x_zinn_timestamp: str,
    x_zinn_signature: str,
    x_zinn_replayed: ReceiveInboundEmailXZinnReplayed | Unset = UNSET,
) -> Any | InboundEmailHeld | InboundEmailResult | None:
    """Ingest a customer's support reply from the mail edge.

     **Unauthenticated by design** — the caller is a Cloudflare Email Routing Worker with no Zinn®
    credential, so an HMAC over `"<timestamp>\\n<body>"` in `X-Zinn-Signature` *is* the authentication.
    The timestamp is inside the signed material and its skew is bounded, so a captured request cannot be
    replayed later.

    This is the inbound half of support email. Before it existed the platform sent notifications from an
    address that accepted mail and discarded it: a customer replied, nothing happened, and neither they
    nor the waiting staff member was told. The ticket is resolved from a **signed token inside the
    `Message-ID`** we set on the outbound notification — nothing in the body, the `From` address or any
    other header selects a tenant, because all of those are chosen by whoever sent the mail.

    Redelivery is the normal case, not the exception: email is at-least-once and a lost response
    guarantees a retry, so a message already filed answers `200` with `duplicate: true` rather than
    appending a second copy.

    ⛔ Unlike the gateway webhooks, a message that **cannot be routed is answered `422`**, not `200`. A
    2xx tells the Worker to accept the mail, and an accepted message that reaches no ticket is the exact
    defect this endpoint exists to remove; `422` makes the Worker reject it so the sender's own mail
    server bounces it back to the customer.

    Args:
        x_zinn_timestamp (str):
        x_zinn_signature (str):
        x_zinn_replayed (ReceiveInboundEmailXZinnReplayed | Unset):
        body (InboundEmail): One parsed inbound message, as the Email Routing Worker sends it.
            Deliberately small: every decision — which ticket, is the sender known, is this a
            duplicate — is made by the engine, so the Worker never needs to understand a ticket.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | InboundEmailHeld | InboundEmailResult
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            x_zinn_timestamp=x_zinn_timestamp,
            x_zinn_signature=x_zinn_signature,
            x_zinn_replayed=x_zinn_replayed,
        )
    ).parsed
