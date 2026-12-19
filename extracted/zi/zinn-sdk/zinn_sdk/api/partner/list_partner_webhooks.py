from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.partner_webhook_list import PartnerWebhookList
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/partner/webhooks",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PartnerWebhookList | None:
    if response.status_code == 200:
        response_200 = PartnerWebhookList.from_dict(response.json())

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
) -> Response[Error | PartnerWebhookList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | PartnerWebhookList]:
    """Your webhook subscriptions, and every event type you may ask for.

     The push half of `/v1/partner/events`. The poll feed remains the authoritative catch-up — a webhook
    is a convenience, and delivery is at least once. Each POST is the envelope `{id, type, topic,
    org_id, subject, text, html, data}` and the event (the `/v1/partner/events` row) is its `data`: de-
    duplicate on `data.id`. The envelope `id` and `X-Zinn-Delivery` are `<subscription id>:<event id>`.
    Never returns a signing secret. Requires `partner.domains`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerWebhookList]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | PartnerWebhookList | None:
    """Your webhook subscriptions, and every event type you may ask for.

     The push half of `/v1/partner/events`. The poll feed remains the authoritative catch-up — a webhook
    is a convenience, and delivery is at least once. Each POST is the envelope `{id, type, topic,
    org_id, subject, text, html, data}` and the event (the `/v1/partner/events` row) is its `data`: de-
    duplicate on `data.id`. The envelope `id` and `X-Zinn-Delivery` are `<subscription id>:<event id>`.
    Never returns a signing secret. Requires `partner.domains`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerWebhookList
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | PartnerWebhookList]:
    """Your webhook subscriptions, and every event type you may ask for.

     The push half of `/v1/partner/events`. The poll feed remains the authoritative catch-up — a webhook
    is a convenience, and delivery is at least once. Each POST is the envelope `{id, type, topic,
    org_id, subject, text, html, data}` and the event (the `/v1/partner/events` row) is its `data`: de-
    duplicate on `data.id`. The envelope `id` and `X-Zinn-Delivery` are `<subscription id>:<event id>`.
    Never returns a signing secret. Requires `partner.domains`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerWebhookList]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | PartnerWebhookList | None:
    """Your webhook subscriptions, and every event type you may ask for.

     The push half of `/v1/partner/events`. The poll feed remains the authoritative catch-up — a webhook
    is a convenience, and delivery is at least once. Each POST is the envelope `{id, type, topic,
    org_id, subject, text, html, data}` and the event (the `/v1/partner/events` row) is its `data`: de-
    duplicate on `data.id`. The envelope `id` and `X-Zinn-Delivery` are `<subscription id>:<event id>`.
    Never returns a signing secret. Requires `partner.domains`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerWebhookList
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
