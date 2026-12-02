from http import HTTPStatus
from typing import Any, cast

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.mail_relay_event_batch import MailRelayEventBatch
from ...models.mail_relay_event_result import MailRelayEventResult
from ...types import Response


def _get_kwargs(
    *,
    body: MailRelayEventBatch,
    x_signature: str,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    headers["x-signature"] = str(x_signature)

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/webhooks/mail-relay-events",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | MailRelayEventResult | None:
    if response.status_code == 200:
        response_200 = MailRelayEventResult.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = cast(Any, None)
        return response_400

    if response.status_code == 503:
        response_503 = cast(Any, None)
        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Any | MailRelayEventResult]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: MailRelayEventBatch,
    x_signature: str,
) -> Response[Any | MailRelayEventResult]:
    """Ingest signed delivery events from our own mail relay.

     **Unauthenticated by design**: the relay holds no Zinn® credential, so `x-signature: base64(HMAC-
    SHA256(secret, raw body))` *is* the authentication. Counts remote deliveries and permanent refusals
    per mailbox, and suspends sending on a mailbox whose last 24 hours are at least 50 refusals and at
    least 20% of its outcomes. With no configured secret it answers `503` and counts nothing. Events
    older than two hours are ignored, so a captured request replayed later changes nothing.

    Args:
        x_signature (str):
        body (MailRelayEventBatch):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | MailRelayEventResult]
    """

    kwargs = _get_kwargs(
        body=body,
        x_signature=x_signature,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: MailRelayEventBatch,
    x_signature: str,
) -> Any | MailRelayEventResult | None:
    """Ingest signed delivery events from our own mail relay.

     **Unauthenticated by design**: the relay holds no Zinn® credential, so `x-signature: base64(HMAC-
    SHA256(secret, raw body))` *is* the authentication. Counts remote deliveries and permanent refusals
    per mailbox, and suspends sending on a mailbox whose last 24 hours are at least 50 refusals and at
    least 20% of its outcomes. With no configured secret it answers `503` and counts nothing. Events
    older than two hours are ignored, so a captured request replayed later changes nothing.

    Args:
        x_signature (str):
        body (MailRelayEventBatch):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | MailRelayEventResult
    """

    return sync_detailed(
        client=client,
        body=body,
        x_signature=x_signature,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: MailRelayEventBatch,
    x_signature: str,
) -> Response[Any | MailRelayEventResult]:
    """Ingest signed delivery events from our own mail relay.

     **Unauthenticated by design**: the relay holds no Zinn® credential, so `x-signature: base64(HMAC-
    SHA256(secret, raw body))` *is* the authentication. Counts remote deliveries and permanent refusals
    per mailbox, and suspends sending on a mailbox whose last 24 hours are at least 50 refusals and at
    least 20% of its outcomes. With no configured secret it answers `503` and counts nothing. Events
    older than two hours are ignored, so a captured request replayed later changes nothing.

    Args:
        x_signature (str):
        body (MailRelayEventBatch):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | MailRelayEventResult]
    """

    kwargs = _get_kwargs(
        body=body,
        x_signature=x_signature,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: MailRelayEventBatch,
    x_signature: str,
) -> Any | MailRelayEventResult | None:
    """Ingest signed delivery events from our own mail relay.

     **Unauthenticated by design**: the relay holds no Zinn® credential, so `x-signature: base64(HMAC-
    SHA256(secret, raw body))` *is* the authentication. Counts remote deliveries and permanent refusals
    per mailbox, and suspends sending on a mailbox whose last 24 hours are at least 50 refusals and at
    least 20% of its outcomes. With no configured secret it answers `503` and counts nothing. Events
    older than two hours are ignored, so a captured request replayed later changes nothing.

    Args:
        x_signature (str):
        body (MailRelayEventBatch):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | MailRelayEventResult
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            x_signature=x_signature,
        )
    ).parsed
