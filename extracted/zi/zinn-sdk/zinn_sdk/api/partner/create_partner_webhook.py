from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.partner_webhook import PartnerWebhook
from ...models.partner_webhook_create import PartnerWebhookCreate
from ...types import Response


def _get_kwargs(
    *,
    body: PartnerWebhookCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/partner/webhooks",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | PartnerWebhook | None:
    if response.status_code == 201:
        response_201 = PartnerWebhook.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | PartnerWebhook]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PartnerWebhookCreate,
) -> Response[Error | PartnerWebhook]:
    """Subscribe an endpoint to your customers' events.

     Returns the signing secret ONCE — store it before you close the response. The subscription starts
    `unverified` and receives only a signed verification POST; answer it 2xx and it becomes `active`.
    Every POST carries `X-Zinn-Signature` (`sha256=` HMAC over `"<X-Zinn-Timestamp>.<raw body>"`),
    `X-Zinn-Delivery` and `X-Zinn-Event`. Re-subscribing an endpoint you already have re-keys and re-
    verifies it. Requires `partner.domains`.

    Args:
        body (PartnerWebhookCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerWebhook]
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
    body: PartnerWebhookCreate,
) -> Error | PartnerWebhook | None:
    """Subscribe an endpoint to your customers' events.

     Returns the signing secret ONCE — store it before you close the response. The subscription starts
    `unverified` and receives only a signed verification POST; answer it 2xx and it becomes `active`.
    Every POST carries `X-Zinn-Signature` (`sha256=` HMAC over `"<X-Zinn-Timestamp>.<raw body>"`),
    `X-Zinn-Delivery` and `X-Zinn-Event`. Re-subscribing an endpoint you already have re-keys and re-
    verifies it. Requires `partner.domains`.

    Args:
        body (PartnerWebhookCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerWebhook
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PartnerWebhookCreate,
) -> Response[Error | PartnerWebhook]:
    """Subscribe an endpoint to your customers' events.

     Returns the signing secret ONCE — store it before you close the response. The subscription starts
    `unverified` and receives only a signed verification POST; answer it 2xx and it becomes `active`.
    Every POST carries `X-Zinn-Signature` (`sha256=` HMAC over `"<X-Zinn-Timestamp>.<raw body>"`),
    `X-Zinn-Delivery` and `X-Zinn-Event`. Re-subscribing an endpoint you already have re-keys and re-
    verifies it. Requires `partner.domains`.

    Args:
        body (PartnerWebhookCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerWebhook]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: PartnerWebhookCreate,
) -> Error | PartnerWebhook | None:
    """Subscribe an endpoint to your customers' events.

     Returns the signing secret ONCE — store it before you close the response. The subscription starts
    `unverified` and receives only a signed verification POST; answer it 2xx and it becomes `active`.
    Every POST carries `X-Zinn-Signature` (`sha256=` HMAC over `"<X-Zinn-Timestamp>.<raw body>"`),
    `X-Zinn-Delivery` and `X-Zinn-Event`. Re-subscribing an endpoint you already have re-keys and re-
    verifies it. Requires `partner.domains`.

    Args:
        body (PartnerWebhookCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerWebhook
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
