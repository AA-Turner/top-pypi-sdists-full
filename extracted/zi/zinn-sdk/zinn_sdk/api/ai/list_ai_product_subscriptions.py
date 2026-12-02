from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ai_product_subscription_list import AiProductSubscriptionList
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ai/subscriptions",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AiProductSubscriptionList | Error | None:
    if response.status_code == 200:
        response_200 = AiProductSubscriptionList.from_dict(response.json())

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
) -> Response[AiProductSubscriptionList | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[AiProductSubscriptionList | Error]:
    """Which sites hold a recurring AI product, and when it next runs.

     The live AI Webmaster and AI Update Guard subscriptions for this organization. Each row carries the
    site, the product, and `cadence_days` — how many days the customer was sold between automatic runs —
    plus `next_due_at`, when the next one falls. `cadence_days` is a NUMBER rather than a rendered
    phrase so a client can say "every 30 days" in the customer's own language. `last_run_at` is null
    when the product has never run, which is not the same as having run and found nothing. Stopped
    subscriptions are omitted. Requires `sites.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AiProductSubscriptionList | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> AiProductSubscriptionList | Error | None:
    """Which sites hold a recurring AI product, and when it next runs.

     The live AI Webmaster and AI Update Guard subscriptions for this organization. Each row carries the
    site, the product, and `cadence_days` — how many days the customer was sold between automatic runs —
    plus `next_due_at`, when the next one falls. `cadence_days` is a NUMBER rather than a rendered
    phrase so a client can say "every 30 days" in the customer's own language. `last_run_at` is null
    when the product has never run, which is not the same as having run and found nothing. Stopped
    subscriptions are omitted. Requires `sites.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AiProductSubscriptionList | Error
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[AiProductSubscriptionList | Error]:
    """Which sites hold a recurring AI product, and when it next runs.

     The live AI Webmaster and AI Update Guard subscriptions for this organization. Each row carries the
    site, the product, and `cadence_days` — how many days the customer was sold between automatic runs —
    plus `next_due_at`, when the next one falls. `cadence_days` is a NUMBER rather than a rendered
    phrase so a client can say "every 30 days" in the customer's own language. `last_run_at` is null
    when the product has never run, which is not the same as having run and found nothing. Stopped
    subscriptions are omitted. Requires `sites.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AiProductSubscriptionList | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> AiProductSubscriptionList | Error | None:
    """Which sites hold a recurring AI product, and when it next runs.

     The live AI Webmaster and AI Update Guard subscriptions for this organization. Each row carries the
    site, the product, and `cadence_days` — how many days the customer was sold between automatic runs —
    plus `next_due_at`, when the next one falls. `cadence_days` is a NUMBER rather than a rendered
    phrase so a client can say "every 30 days" in the customer's own language. `last_run_at` is null
    when the product has never run, which is not the same as having run and found nothing. Stopped
    subscriptions are omitted. Requires `sites.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AiProductSubscriptionList | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
        )
    ).parsed
