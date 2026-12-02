from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ai_image_credential_list import AiImageCredentialList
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
        "url": "/v1/ai/images/credentials",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AiImageCredentialList | Error | None:
    if response.status_code == 200:
        response_200 = AiImageCredentialList.from_dict(response.json())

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
) -> Response[AiImageCredentialList | Error]:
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
) -> Response[AiImageCredentialList | Error]:
    """The organization's own image-provider keys.

     The BYO **image** keys this org has stored. ⛔ A different set from `/v1/ai/credentials`: those are
    text keys. A customer may hold an OpenAI image key and an Anthropic text key, the provider sets do
    not overlap (Anthropic publishes no image model, xAI no text model we use), and one enum offering
    both would let them save a combination that can never work.

    ⛔⛔ **These are OPTIONAL.** Image generation runs on platform credentials against the org's AI
    credits by default; a key here is the opt-in switch to their own provider account. No key does
    **not** mean no images. Requires `sites.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AiImageCredentialList | Error]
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
) -> AiImageCredentialList | Error | None:
    """The organization's own image-provider keys.

     The BYO **image** keys this org has stored. ⛔ A different set from `/v1/ai/credentials`: those are
    text keys. A customer may hold an OpenAI image key and an Anthropic text key, the provider sets do
    not overlap (Anthropic publishes no image model, xAI no text model we use), and one enum offering
    both would let them save a combination that can never work.

    ⛔⛔ **These are OPTIONAL.** Image generation runs on platform credentials against the org's AI
    credits by default; a key here is the opt-in switch to their own provider account. No key does
    **not** mean no images. Requires `sites.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AiImageCredentialList | Error
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[AiImageCredentialList | Error]:
    """The organization's own image-provider keys.

     The BYO **image** keys this org has stored. ⛔ A different set from `/v1/ai/credentials`: those are
    text keys. A customer may hold an OpenAI image key and an Anthropic text key, the provider sets do
    not overlap (Anthropic publishes no image model, xAI no text model we use), and one enum offering
    both would let them save a combination that can never work.

    ⛔⛔ **These are OPTIONAL.** Image generation runs on platform credentials against the org's AI
    credits by default; a key here is the opt-in switch to their own provider account. No key does
    **not** mean no images. Requires `sites.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AiImageCredentialList | Error]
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
) -> AiImageCredentialList | Error | None:
    """The organization's own image-provider keys.

     The BYO **image** keys this org has stored. ⛔ A different set from `/v1/ai/credentials`: those are
    text keys. A customer may hold an OpenAI image key and an Anthropic text key, the provider sets do
    not overlap (Anthropic publishes no image model, xAI no text model we use), and one enum offering
    both would let them save a combination that can never work.

    ⛔⛔ **These are OPTIONAL.** Image generation runs on platform credentials against the org's AI
    credits by default; a key here is the opt-in switch to their own provider account. No key does
    **not** mean no images. Requires `sites.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AiImageCredentialList | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
        )
    ).parsed
