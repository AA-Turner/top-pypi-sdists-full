from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ai_model_list import AiModelList
from ...models.ai_provider_code import AiProviderCode
from ...models.error import Error
from ...models.list_ai_models_modality import ListAiModelsModality
from ...models.list_ai_models_status import ListAiModelsStatus
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    provider: AiProviderCode | Unset = UNSET,
    modality: ListAiModelsModality | Unset = UNSET,
    status: ListAiModelsStatus | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_provider: str | Unset = UNSET
    if not isinstance(provider, Unset):
        json_provider = provider.value

    params["provider"] = json_provider

    json_modality: str | Unset = UNSET
    if not isinstance(modality, Unset):
        json_modality = modality.value

    params["modality"] = json_modality

    json_status: str | Unset = UNSET
    if not isinstance(status, Unset):
        json_status = status.value

    params["status"] = json_status

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ai/models",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AiModelList | Error | None:
    if response.status_code == 200:
        response_200 = AiModelList.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[AiModelList | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    provider: AiProviderCode | Unset = UNSET,
    modality: ListAiModelsModality | Unset = UNSET,
    status: ListAiModelsStatus | Unset = UNSET,
) -> Response[AiModelList | Error]:
    """The live model catalogue.

     Models read from each provider's own endpoint and **proven against our prompts** before being
    offered. ⚖️ Owner instruction 2026-08-20: *"auto update of the latest models they release so it
    stays up to date … and it must test it works with our system and prompts."*

    ⛔ Returns `verified` models only unless `status=all` is passed. A `discovered` row has been listed
    by the provider and never called by us; offering one is how a customer's scheduled run fails on a
    model nobody has ever tried. Requires `links.view`.

    Args:
        provider (AiProviderCode | Unset): An LLM vendor a customer may bring their own key for.
            `xai` was added by W24-G on the owner's 2026-08-20 instruction naming Grok alongside
            Claude and ChatGPT.
        modality (ListAiModelsModality | Unset):
        status (ListAiModelsStatus | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AiModelList | Error]
    """

    kwargs = _get_kwargs(
        provider=provider,
        modality=modality,
        status=status,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    provider: AiProviderCode | Unset = UNSET,
    modality: ListAiModelsModality | Unset = UNSET,
    status: ListAiModelsStatus | Unset = UNSET,
) -> AiModelList | Error | None:
    """The live model catalogue.

     Models read from each provider's own endpoint and **proven against our prompts** before being
    offered. ⚖️ Owner instruction 2026-08-20: *"auto update of the latest models they release so it
    stays up to date … and it must test it works with our system and prompts."*

    ⛔ Returns `verified` models only unless `status=all` is passed. A `discovered` row has been listed
    by the provider and never called by us; offering one is how a customer's scheduled run fails on a
    model nobody has ever tried. Requires `links.view`.

    Args:
        provider (AiProviderCode | Unset): An LLM vendor a customer may bring their own key for.
            `xai` was added by W24-G on the owner's 2026-08-20 instruction naming Grok alongside
            Claude and ChatGPT.
        modality (ListAiModelsModality | Unset):
        status (ListAiModelsStatus | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AiModelList | Error
    """

    return sync_detailed(
        client=client,
        provider=provider,
        modality=modality,
        status=status,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    provider: AiProviderCode | Unset = UNSET,
    modality: ListAiModelsModality | Unset = UNSET,
    status: ListAiModelsStatus | Unset = UNSET,
) -> Response[AiModelList | Error]:
    """The live model catalogue.

     Models read from each provider's own endpoint and **proven against our prompts** before being
    offered. ⚖️ Owner instruction 2026-08-20: *"auto update of the latest models they release so it
    stays up to date … and it must test it works with our system and prompts."*

    ⛔ Returns `verified` models only unless `status=all` is passed. A `discovered` row has been listed
    by the provider and never called by us; offering one is how a customer's scheduled run fails on a
    model nobody has ever tried. Requires `links.view`.

    Args:
        provider (AiProviderCode | Unset): An LLM vendor a customer may bring their own key for.
            `xai` was added by W24-G on the owner's 2026-08-20 instruction naming Grok alongside
            Claude and ChatGPT.
        modality (ListAiModelsModality | Unset):
        status (ListAiModelsStatus | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AiModelList | Error]
    """

    kwargs = _get_kwargs(
        provider=provider,
        modality=modality,
        status=status,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    provider: AiProviderCode | Unset = UNSET,
    modality: ListAiModelsModality | Unset = UNSET,
    status: ListAiModelsStatus | Unset = UNSET,
) -> AiModelList | Error | None:
    """The live model catalogue.

     Models read from each provider's own endpoint and **proven against our prompts** before being
    offered. ⚖️ Owner instruction 2026-08-20: *"auto update of the latest models they release so it
    stays up to date … and it must test it works with our system and prompts."*

    ⛔ Returns `verified` models only unless `status=all` is passed. A `discovered` row has been listed
    by the provider and never called by us; offering one is how a customer's scheduled run fails on a
    model nobody has ever tried. Requires `links.view`.

    Args:
        provider (AiProviderCode | Unset): An LLM vendor a customer may bring their own key for.
            `xai` was added by W24-G on the owner's 2026-08-20 instruction naming Grok alongside
            Claude and ChatGPT.
        modality (ListAiModelsModality | Unset):
        status (ListAiModelsStatus | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AiModelList | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            provider=provider,
            modality=modality,
            status=status,
        )
    ).parsed
