from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ai_image_provider_availability_list import AiImageProviderAvailabilityList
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
        "url": "/v1/ai/images/providers",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AiImageProviderAvailabilityList | Error | None:
    if response.status_code == 200:
        response_200 = AiImageProviderAvailabilityList.from_dict(response.json())

        return response_200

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
) -> Response[AiImageProviderAvailabilityList | Error]:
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
) -> Response[AiImageProviderAvailabilityList | Error]:
    """Which image providers this organisation can actually generate with.

     Whether each provider can draw **right now, for this org**, and a machine-readable `reason` when it
    cannot. Requires `sites.view`.

    ⚖️ Owner ruling 2026-08-20 — *"declare capabilities; warn BEFORE they pick"*. That was built for a
    model's capabilities and never for the provider itself, which is the coarser and far more expensive
    version of the same question. Measured on production 2026-08-21: the live picker offered **OpenAI**
    and **xAI Grok** as ordinary enabled choices and both answered `422` on every request, because the
    estate holds a key for neither and no customer key could promote a model on its own.

    ⛔ `reason` is a **code**, never a sentence — `no_key`, `no_model`, `key_broken`, or empty when
    usable. Every string a customer reads is translated into 57 languages (§2.19), so a message
    assembled in the engine is an English message on a German screen.

    ⛔ `usable` and `key_broken` are independent. With platform credits behind it, a provider whose
    customer key has failed its last check is still usable — and the customer still needs telling, which
    is why both fields travel.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AiImageProviderAvailabilityList | Error]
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
) -> AiImageProviderAvailabilityList | Error | None:
    """Which image providers this organisation can actually generate with.

     Whether each provider can draw **right now, for this org**, and a machine-readable `reason` when it
    cannot. Requires `sites.view`.

    ⚖️ Owner ruling 2026-08-20 — *"declare capabilities; warn BEFORE they pick"*. That was built for a
    model's capabilities and never for the provider itself, which is the coarser and far more expensive
    version of the same question. Measured on production 2026-08-21: the live picker offered **OpenAI**
    and **xAI Grok** as ordinary enabled choices and both answered `422` on every request, because the
    estate holds a key for neither and no customer key could promote a model on its own.

    ⛔ `reason` is a **code**, never a sentence — `no_key`, `no_model`, `key_broken`, or empty when
    usable. Every string a customer reads is translated into 57 languages (§2.19), so a message
    assembled in the engine is an English message on a German screen.

    ⛔ `usable` and `key_broken` are independent. With platform credits behind it, a provider whose
    customer key has failed its last check is still usable — and the customer still needs telling, which
    is why both fields travel.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AiImageProviderAvailabilityList | Error
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[AiImageProviderAvailabilityList | Error]:
    """Which image providers this organisation can actually generate with.

     Whether each provider can draw **right now, for this org**, and a machine-readable `reason` when it
    cannot. Requires `sites.view`.

    ⚖️ Owner ruling 2026-08-20 — *"declare capabilities; warn BEFORE they pick"*. That was built for a
    model's capabilities and never for the provider itself, which is the coarser and far more expensive
    version of the same question. Measured on production 2026-08-21: the live picker offered **OpenAI**
    and **xAI Grok** as ordinary enabled choices and both answered `422` on every request, because the
    estate holds a key for neither and no customer key could promote a model on its own.

    ⛔ `reason` is a **code**, never a sentence — `no_key`, `no_model`, `key_broken`, or empty when
    usable. Every string a customer reads is translated into 57 languages (§2.19), so a message
    assembled in the engine is an English message on a German screen.

    ⛔ `usable` and `key_broken` are independent. With platform credits behind it, a provider whose
    customer key has failed its last check is still usable — and the customer still needs telling, which
    is why both fields travel.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AiImageProviderAvailabilityList | Error]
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
) -> AiImageProviderAvailabilityList | Error | None:
    """Which image providers this organisation can actually generate with.

     Whether each provider can draw **right now, for this org**, and a machine-readable `reason` when it
    cannot. Requires `sites.view`.

    ⚖️ Owner ruling 2026-08-20 — *"declare capabilities; warn BEFORE they pick"*. That was built for a
    model's capabilities and never for the provider itself, which is the coarser and far more expensive
    version of the same question. Measured on production 2026-08-21: the live picker offered **OpenAI**
    and **xAI Grok** as ordinary enabled choices and both answered `422` on every request, because the
    estate holds a key for neither and no customer key could promote a model on its own.

    ⛔ `reason` is a **code**, never a sentence — `no_key`, `no_model`, `key_broken`, or empty when
    usable. Every string a customer reads is translated into 57 languages (§2.19), so a message
    assembled in the engine is an English message on a German screen.

    ⛔ `usable` and `key_broken` are independent. With platform credits behind it, a provider whose
    customer key has failed its last check is still usable — and the customer still needs telling, which
    is why both fields travel.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AiImageProviderAvailabilityList | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
        )
    ).parsed
