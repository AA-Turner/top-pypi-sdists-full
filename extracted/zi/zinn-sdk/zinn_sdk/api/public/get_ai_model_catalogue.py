from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ai_model_catalogue_envelope import AiModelCatalogueEnvelope
from ...models.error import Error
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ai-model-catalogue",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AiModelCatalogueEnvelope | Error | None:
    if response.status_code == 200:
        response_200 = AiModelCatalogueEnvelope.from_dict(response.json())

        return response_200

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AiModelCatalogueEnvelope | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[AiModelCatalogueEnvelope | Error]:
    """The signed catalogue of AI models the Zinn® plugins offer.

     The list of AI providers' models, prices and per-task recommendations that the shared AI core in the
    Zinn® WordPress plugins shows under Settings → AI providers. A plugin fetches it (only when its
    owner opts in) so model lists and prices stay current between plugin releases.

    Public and unauthenticated, takes no parameters and records nothing about the caller. The body is a
    signed envelope returned byte for byte as published: `payload` is the base64 of the exact catalogue
    JSON bytes and `signature` is an Ed25519 (libsodium `crypto_sign_detached`) signature over those
    bytes by the key named in `key_id`. A plugin verifies the signature against the public key built
    into it before decoding anything, and refuses a bad signature, an unknown `key_id`, another
    `format`, or a catalogue older than the one it already has. Cacheable for an hour.

    The catalogue keeps itself current (owner decision 2026-10-13): a daily workflow reads every
    provider's model list, adds new models, keeps the newest two of each family `current` and marks
    older ones `retiring` with the `successor` a saved choice should move to, then re-signs and stores a
    new release — which this endpoint serves within the hour, with no deploy. Each model carries
    `family`, `released`, `status`, `capabilities`, `max_output_tokens` and its price; image models are
    listed under `image_models`, and `recommended` includes an `image` task.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AiModelCatalogueEnvelope | Error]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> AiModelCatalogueEnvelope | Error | None:
    """The signed catalogue of AI models the Zinn® plugins offer.

     The list of AI providers' models, prices and per-task recommendations that the shared AI core in the
    Zinn® WordPress plugins shows under Settings → AI providers. A plugin fetches it (only when its
    owner opts in) so model lists and prices stay current between plugin releases.

    Public and unauthenticated, takes no parameters and records nothing about the caller. The body is a
    signed envelope returned byte for byte as published: `payload` is the base64 of the exact catalogue
    JSON bytes and `signature` is an Ed25519 (libsodium `crypto_sign_detached`) signature over those
    bytes by the key named in `key_id`. A plugin verifies the signature against the public key built
    into it before decoding anything, and refuses a bad signature, an unknown `key_id`, another
    `format`, or a catalogue older than the one it already has. Cacheable for an hour.

    The catalogue keeps itself current (owner decision 2026-10-13): a daily workflow reads every
    provider's model list, adds new models, keeps the newest two of each family `current` and marks
    older ones `retiring` with the `successor` a saved choice should move to, then re-signs and stores a
    new release — which this endpoint serves within the hour, with no deploy. Each model carries
    `family`, `released`, `status`, `capabilities`, `max_output_tokens` and its price; image models are
    listed under `image_models`, and `recommended` includes an `image` task.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AiModelCatalogueEnvelope | Error
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[AiModelCatalogueEnvelope | Error]:
    """The signed catalogue of AI models the Zinn® plugins offer.

     The list of AI providers' models, prices and per-task recommendations that the shared AI core in the
    Zinn® WordPress plugins shows under Settings → AI providers. A plugin fetches it (only when its
    owner opts in) so model lists and prices stay current between plugin releases.

    Public and unauthenticated, takes no parameters and records nothing about the caller. The body is a
    signed envelope returned byte for byte as published: `payload` is the base64 of the exact catalogue
    JSON bytes and `signature` is an Ed25519 (libsodium `crypto_sign_detached`) signature over those
    bytes by the key named in `key_id`. A plugin verifies the signature against the public key built
    into it before decoding anything, and refuses a bad signature, an unknown `key_id`, another
    `format`, or a catalogue older than the one it already has. Cacheable for an hour.

    The catalogue keeps itself current (owner decision 2026-10-13): a daily workflow reads every
    provider's model list, adds new models, keeps the newest two of each family `current` and marks
    older ones `retiring` with the `successor` a saved choice should move to, then re-signs and stores a
    new release — which this endpoint serves within the hour, with no deploy. Each model carries
    `family`, `released`, `status`, `capabilities`, `max_output_tokens` and its price; image models are
    listed under `image_models`, and `recommended` includes an `image` task.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AiModelCatalogueEnvelope | Error]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> AiModelCatalogueEnvelope | Error | None:
    """The signed catalogue of AI models the Zinn® plugins offer.

     The list of AI providers' models, prices and per-task recommendations that the shared AI core in the
    Zinn® WordPress plugins shows under Settings → AI providers. A plugin fetches it (only when its
    owner opts in) so model lists and prices stay current between plugin releases.

    Public and unauthenticated, takes no parameters and records nothing about the caller. The body is a
    signed envelope returned byte for byte as published: `payload` is the base64 of the exact catalogue
    JSON bytes and `signature` is an Ed25519 (libsodium `crypto_sign_detached`) signature over those
    bytes by the key named in `key_id`. A plugin verifies the signature against the public key built
    into it before decoding anything, and refuses a bad signature, an unknown `key_id`, another
    `format`, or a catalogue older than the one it already has. Cacheable for an hour.

    The catalogue keeps itself current (owner decision 2026-10-13): a daily workflow reads every
    provider's model list, adds new models, keeps the newest two of each family `current` and marks
    older ones `retiring` with the `successor` a saved choice should move to, then re-signs and stores a
    new release — which this endpoint serves within the hour, with no deploy. Each model carries
    `family`, `released`, `status`, `capabilities`, `max_output_tokens` and its price; image models are
    listed under `image_models`, and `recommended` includes an `image` task.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AiModelCatalogueEnvelope | Error
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
