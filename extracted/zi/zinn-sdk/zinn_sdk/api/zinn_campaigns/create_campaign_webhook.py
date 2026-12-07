from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.campaign_webhook_with_secret import CampaignWebhookWithSecret
from ...models.campaign_webhook_write import CampaignWebhookWrite
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: CampaignWebhookWrite,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/email-marketing/webhooks",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> CampaignWebhookWithSecret | Error | None:
    if response.status_code == 201:
        response_201 = CampaignWebhookWithSecret.from_dict(response.json())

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
) -> Response[CampaignWebhookWithSecret | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: CampaignWebhookWrite,
    org_id: UUID | Unset = UNSET,
) -> Response[CampaignWebhookWithSecret | Error]:
    """Add an outgoing webhook; returns its signing secret, shown once.

     Gated on `email_marketing.manage`. The URL must be `https://` with no credentials in it. Each POST
    carries `X-Zinn-Signature: sha256=<hex>`, the HMAC-SHA256 of `<X-Zinn-Timestamp>.<raw body>` keyed
    by the secret, plus `X-Zinn-Event` and `X-Zinn-Delivery` (an idempotency key). A non-2xx answer is
    retried with back-off and every attempt is logged.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CampaignWebhookWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CampaignWebhookWithSecret | Error]
    """

    kwargs = _get_kwargs(
        body=body,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: CampaignWebhookWrite,
    org_id: UUID | Unset = UNSET,
) -> CampaignWebhookWithSecret | Error | None:
    """Add an outgoing webhook; returns its signing secret, shown once.

     Gated on `email_marketing.manage`. The URL must be `https://` with no credentials in it. Each POST
    carries `X-Zinn-Signature: sha256=<hex>`, the HMAC-SHA256 of `<X-Zinn-Timestamp>.<raw body>` keyed
    by the secret, plus `X-Zinn-Event` and `X-Zinn-Delivery` (an idempotency key). A non-2xx answer is
    retried with back-off and every attempt is logged.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CampaignWebhookWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CampaignWebhookWithSecret | Error
    """

    return sync_detailed(
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: CampaignWebhookWrite,
    org_id: UUID | Unset = UNSET,
) -> Response[CampaignWebhookWithSecret | Error]:
    """Add an outgoing webhook; returns its signing secret, shown once.

     Gated on `email_marketing.manage`. The URL must be `https://` with no credentials in it. Each POST
    carries `X-Zinn-Signature: sha256=<hex>`, the HMAC-SHA256 of `<X-Zinn-Timestamp>.<raw body>` keyed
    by the secret, plus `X-Zinn-Event` and `X-Zinn-Delivery` (an idempotency key). A non-2xx answer is
    retried with back-off and every attempt is logged.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CampaignWebhookWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CampaignWebhookWithSecret | Error]
    """

    kwargs = _get_kwargs(
        body=body,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: CampaignWebhookWrite,
    org_id: UUID | Unset = UNSET,
) -> CampaignWebhookWithSecret | Error | None:
    """Add an outgoing webhook; returns its signing secret, shown once.

     Gated on `email_marketing.manage`. The URL must be `https://` with no credentials in it. Each POST
    carries `X-Zinn-Signature: sha256=<hex>`, the HMAC-SHA256 of `<X-Zinn-Timestamp>.<raw body>` keyed
    by the secret, plus `X-Zinn-Event` and `X-Zinn-Delivery` (an idempotency key). A non-2xx answer is
    retried with back-off and every attempt is logged.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CampaignWebhookWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CampaignWebhookWithSecret | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
