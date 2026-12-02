from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.receive_reseller_webhook_body import ReceiveResellerWebhookBody
from ...models.webhook_ack import WebhookAck
from ...types import Response


def _get_kwargs(
    code: str,
    org_id: UUID,
    *,
    body: ReceiveResellerWebhookBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/reseller/webhooks/{code}/{org_id}".format(
            code=quote(str(code), safe=""),
            org_id=quote(str(org_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | WebhookAck | None:
    if response.status_code == 200:
        response_200 = WebhookAck.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())

        return response_400

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | WebhookAck]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    code: str,
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ReceiveResellerWebhookBody,
) -> Response[Error | WebhookAck]:
    """Ingest a signed callback from a reseller's OWN payment gateway.

     **Unauthenticated by design**, exactly like the platform callbacks above — the provider's signature
    over the raw body *is* the authentication. What differs is whose secret it is verified against: this
    endpoint resolves the reseller's own credential from Vault first, because `/v1/webhooks/{code}`
    verifies against **Zinn®'s** secret and answers `400 INVALID_SIGNATURE` to anything a reseller's
    account sends it. Without this endpoint a BYO gateway can charge but never settle asynchronously —
    no SCA completion, no mandate confirmation, no crypto IPN.

    ⛔ A valid signature is **not** an authorization to touch a tenant. It proves only that the delivery
    came from the account we hold keys for; the event may act only on organizations that bill back to
    this reseller, and anything else is acknowledged with 200 and changes nothing. Replays are expected
    and converge on a dedupe key namespaced per reseller, so two accounts delivering the same provider
    event id cannot silently cancel each other out.

    Args:
        code (str):
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ReceiveResellerWebhookBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | WebhookAck]
    """

    kwargs = _get_kwargs(
        code=code,
        org_id=org_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    code: str,
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ReceiveResellerWebhookBody,
) -> Error | WebhookAck | None:
    """Ingest a signed callback from a reseller's OWN payment gateway.

     **Unauthenticated by design**, exactly like the platform callbacks above — the provider's signature
    over the raw body *is* the authentication. What differs is whose secret it is verified against: this
    endpoint resolves the reseller's own credential from Vault first, because `/v1/webhooks/{code}`
    verifies against **Zinn®'s** secret and answers `400 INVALID_SIGNATURE` to anything a reseller's
    account sends it. Without this endpoint a BYO gateway can charge but never settle asynchronously —
    no SCA completion, no mandate confirmation, no crypto IPN.

    ⛔ A valid signature is **not** an authorization to touch a tenant. It proves only that the delivery
    came from the account we hold keys for; the event may act only on organizations that bill back to
    this reseller, and anything else is acknowledged with 200 and changes nothing. Replays are expected
    and converge on a dedupe key namespaced per reseller, so two accounts delivering the same provider
    event id cannot silently cancel each other out.

    Args:
        code (str):
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ReceiveResellerWebhookBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | WebhookAck
    """

    return sync_detailed(
        code=code,
        org_id=org_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    code: str,
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ReceiveResellerWebhookBody,
) -> Response[Error | WebhookAck]:
    """Ingest a signed callback from a reseller's OWN payment gateway.

     **Unauthenticated by design**, exactly like the platform callbacks above — the provider's signature
    over the raw body *is* the authentication. What differs is whose secret it is verified against: this
    endpoint resolves the reseller's own credential from Vault first, because `/v1/webhooks/{code}`
    verifies against **Zinn®'s** secret and answers `400 INVALID_SIGNATURE` to anything a reseller's
    account sends it. Without this endpoint a BYO gateway can charge but never settle asynchronously —
    no SCA completion, no mandate confirmation, no crypto IPN.

    ⛔ A valid signature is **not** an authorization to touch a tenant. It proves only that the delivery
    came from the account we hold keys for; the event may act only on organizations that bill back to
    this reseller, and anything else is acknowledged with 200 and changes nothing. Replays are expected
    and converge on a dedupe key namespaced per reseller, so two accounts delivering the same provider
    event id cannot silently cancel each other out.

    Args:
        code (str):
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ReceiveResellerWebhookBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | WebhookAck]
    """

    kwargs = _get_kwargs(
        code=code,
        org_id=org_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    code: str,
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ReceiveResellerWebhookBody,
) -> Error | WebhookAck | None:
    """Ingest a signed callback from a reseller's OWN payment gateway.

     **Unauthenticated by design**, exactly like the platform callbacks above — the provider's signature
    over the raw body *is* the authentication. What differs is whose secret it is verified against: this
    endpoint resolves the reseller's own credential from Vault first, because `/v1/webhooks/{code}`
    verifies against **Zinn®'s** secret and answers `400 INVALID_SIGNATURE` to anything a reseller's
    account sends it. Without this endpoint a BYO gateway can charge but never settle asynchronously —
    no SCA completion, no mandate confirmation, no crypto IPN.

    ⛔ A valid signature is **not** an authorization to touch a tenant. It proves only that the delivery
    came from the account we hold keys for; the event may act only on organizations that bill back to
    this reseller, and anything else is acknowledged with 200 and changes nothing. Replays are expected
    and converge on a dedupe key namespaced per reseller, so two accounts delivering the same provider
    event id cannot silently cancel each other out.

    Args:
        code (str):
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ReceiveResellerWebhookBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | WebhookAck
    """

    return (
        await asyncio_detailed(
            code=code,
            org_id=org_id,
            client=client,
            body=body,
        )
    ).parsed
