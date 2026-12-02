from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ai_credential import AiCredential
from ...models.ai_credential_create import AiCredentialCreate
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: AiCredentialCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ai/credentials",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AiCredential | Error | None:
    if response.status_code == 201:
        response_201 = AiCredential.from_dict(response.json())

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
) -> Response[AiCredential | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AiCredentialCreate,
) -> Response[AiCredential | Error]:
    """Store an AI provider key for this organization.

     Puts the key in Vault and records a pointer. Any existing live key for the same provider is revoked
    in the same transaction — one live key per provider, because two is not a richer model, it is an
    ambiguity about which key we are about to spend the customer's money through.

    ⚖️ **The key is TESTED before this responds** — owner instruction 2026-08-20: *"we need to test the
    api keys when they add them."* A **real** completion with our own prompts and tool format, not the
    free authentication probe: the narrower question is one a screen would render as a green tick while
    a recipe fails on its first run. The response carries `state`, `last_error` and `tested_on_save`.

    ⛔⛔ **A FAILED TEST DOES NOT FAIL THE SAVE.** The key is already in Vault by then. Refusing would
    leave a customer who pasted a valid key with an empty screen and no way to tell "we could not reach
    the provider" from "you typed it wrong", while the secret sat stored. They get it saved, the state
    set honestly, and the provider's own reason to act on. A `422` still means nothing was stored
    anywhere.

    ⭐ The provider's model catalogue is also filled from this key in the same call — a free
    authenticated read that costs the customer nothing, and the only opportunity we get for a vendor we
    hold no platform key for.

    ⛔ Vault is written **before** the row, and the row is created only if that succeeded. A `422` means
    nothing was stored anywhere: an unreachable secret store is a refusal, never a silent skip that
    leaves the customer believing their key was saved. Requires `billing.payment.manage`.

    Args:
        body (AiCredentialCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AiCredential | Error]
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
    body: AiCredentialCreate,
) -> AiCredential | Error | None:
    """Store an AI provider key for this organization.

     Puts the key in Vault and records a pointer. Any existing live key for the same provider is revoked
    in the same transaction — one live key per provider, because two is not a richer model, it is an
    ambiguity about which key we are about to spend the customer's money through.

    ⚖️ **The key is TESTED before this responds** — owner instruction 2026-08-20: *"we need to test the
    api keys when they add them."* A **real** completion with our own prompts and tool format, not the
    free authentication probe: the narrower question is one a screen would render as a green tick while
    a recipe fails on its first run. The response carries `state`, `last_error` and `tested_on_save`.

    ⛔⛔ **A FAILED TEST DOES NOT FAIL THE SAVE.** The key is already in Vault by then. Refusing would
    leave a customer who pasted a valid key with an empty screen and no way to tell "we could not reach
    the provider" from "you typed it wrong", while the secret sat stored. They get it saved, the state
    set honestly, and the provider's own reason to act on. A `422` still means nothing was stored
    anywhere.

    ⭐ The provider's model catalogue is also filled from this key in the same call — a free
    authenticated read that costs the customer nothing, and the only opportunity we get for a vendor we
    hold no platform key for.

    ⛔ Vault is written **before** the row, and the row is created only if that succeeded. A `422` means
    nothing was stored anywhere: an unreachable secret store is a refusal, never a silent skip that
    leaves the customer believing their key was saved. Requires `billing.payment.manage`.

    Args:
        body (AiCredentialCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AiCredential | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AiCredentialCreate,
) -> Response[AiCredential | Error]:
    """Store an AI provider key for this organization.

     Puts the key in Vault and records a pointer. Any existing live key for the same provider is revoked
    in the same transaction — one live key per provider, because two is not a richer model, it is an
    ambiguity about which key we are about to spend the customer's money through.

    ⚖️ **The key is TESTED before this responds** — owner instruction 2026-08-20: *"we need to test the
    api keys when they add them."* A **real** completion with our own prompts and tool format, not the
    free authentication probe: the narrower question is one a screen would render as a green tick while
    a recipe fails on its first run. The response carries `state`, `last_error` and `tested_on_save`.

    ⛔⛔ **A FAILED TEST DOES NOT FAIL THE SAVE.** The key is already in Vault by then. Refusing would
    leave a customer who pasted a valid key with an empty screen and no way to tell "we could not reach
    the provider" from "you typed it wrong", while the secret sat stored. They get it saved, the state
    set honestly, and the provider's own reason to act on. A `422` still means nothing was stored
    anywhere.

    ⭐ The provider's model catalogue is also filled from this key in the same call — a free
    authenticated read that costs the customer nothing, and the only opportunity we get for a vendor we
    hold no platform key for.

    ⛔ Vault is written **before** the row, and the row is created only if that succeeded. A `422` means
    nothing was stored anywhere: an unreachable secret store is a refusal, never a silent skip that
    leaves the customer believing their key was saved. Requires `billing.payment.manage`.

    Args:
        body (AiCredentialCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AiCredential | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: AiCredentialCreate,
) -> AiCredential | Error | None:
    """Store an AI provider key for this organization.

     Puts the key in Vault and records a pointer. Any existing live key for the same provider is revoked
    in the same transaction — one live key per provider, because two is not a richer model, it is an
    ambiguity about which key we are about to spend the customer's money through.

    ⚖️ **The key is TESTED before this responds** — owner instruction 2026-08-20: *"we need to test the
    api keys when they add them."* A **real** completion with our own prompts and tool format, not the
    free authentication probe: the narrower question is one a screen would render as a green tick while
    a recipe fails on its first run. The response carries `state`, `last_error` and `tested_on_save`.

    ⛔⛔ **A FAILED TEST DOES NOT FAIL THE SAVE.** The key is already in Vault by then. Refusing would
    leave a customer who pasted a valid key with an empty screen and no way to tell "we could not reach
    the provider" from "you typed it wrong", while the secret sat stored. They get it saved, the state
    set honestly, and the provider's own reason to act on. A `422` still means nothing was stored
    anywhere.

    ⭐ The provider's model catalogue is also filled from this key in the same call — a free
    authenticated read that costs the customer nothing, and the only opportunity we get for a vendor we
    hold no platform key for.

    ⛔ Vault is written **before** the row, and the row is created only if that succeeded. A `422` means
    nothing was stored anywhere: an unreachable secret store is a refusal, never a silent skip that
    leaves the customer believing their key was saved. Requires `billing.payment.manage`.

    Args:
        body (AiCredentialCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AiCredential | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
