from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ai_provider_option_list import AiProviderOptionList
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
        "url": "/v1/ai/providers",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AiProviderOptionList | Error | None:
    if response.status_code == 200:
        response_200 = AiProviderOptionList.from_dict(response.json())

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
) -> Response[AiProviderOptionList | Error]:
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
) -> Response[AiProviderOptionList | Error]:
    """Which AI vendors are available, and whether this organization can use each.

     ⚖️ The owner's *"it should first only be available if they have ai keys set and tell them which
    ones"* as data. Each entry says whether **our credits** cover that vendor, what state **this org's**
    key for it is in, and how many of its models we have proven against our own prompts.

    ⚖️ Note the funding order the owner settled on 2026-08-20: credit packs are the **default** route
    and BYO keys the alternative, so a provider with `covered_by_credits: true` is usable with no key at
    all. Requires `links.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AiProviderOptionList | Error]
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
) -> AiProviderOptionList | Error | None:
    """Which AI vendors are available, and whether this organization can use each.

     ⚖️ The owner's *"it should first only be available if they have ai keys set and tell them which
    ones"* as data. Each entry says whether **our credits** cover that vendor, what state **this org's**
    key for it is in, and how many of its models we have proven against our own prompts.

    ⚖️ Note the funding order the owner settled on 2026-08-20: credit packs are the **default** route
    and BYO keys the alternative, so a provider with `covered_by_credits: true` is usable with no key at
    all. Requires `links.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AiProviderOptionList | Error
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[AiProviderOptionList | Error]:
    """Which AI vendors are available, and whether this organization can use each.

     ⚖️ The owner's *"it should first only be available if they have ai keys set and tell them which
    ones"* as data. Each entry says whether **our credits** cover that vendor, what state **this org's**
    key for it is in, and how many of its models we have proven against our own prompts.

    ⚖️ Note the funding order the owner settled on 2026-08-20: credit packs are the **default** route
    and BYO keys the alternative, so a provider with `covered_by_credits: true` is usable with no key at
    all. Requires `links.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AiProviderOptionList | Error]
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
) -> AiProviderOptionList | Error | None:
    """Which AI vendors are available, and whether this organization can use each.

     ⚖️ The owner's *"it should first only be available if they have ai keys set and tell them which
    ones"* as data. Each entry says whether **our credits** cover that vendor, what state **this org's**
    key for it is in, and how many of its models we have proven against our own prompts.

    ⚖️ Note the funding order the owner settled on 2026-08-20: credit packs are the **default** route
    and BYO keys the alternative, so a provider with `covered_by_credits: true` is usable with no key at
    all. Requires `links.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AiProviderOptionList | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
        )
    ).parsed
