from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_visibility_envelope import AdminVisibilityEnvelope
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    org_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/customers/{org_id}/connected-accounts".format(
            org_id=quote(str(org_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminVisibilityEnvelope | Error | None:
    if response.status_code == 200:
        response_200 = AdminVisibilityEnvelope.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AdminVisibilityEnvelope | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdminVisibilityEnvelope | Error]:
    """Every credential-bearing integration the customer holds (staff).

     ⚖️ Owner ruling 2026-09-01 — staff get full visibility of connected accounts, and **tokens stay in
    Vault**. Names, status, scope, last-used and a Vault **pointer** (`secret_ref` — a location, never a
    secret). No response field on this endpoint can carry a credential value.

    Seven registries are enumerated: driver credentials (`credential_connections`), BYO LLM keys, image-
    generation keys, the email sending provider, object-storage buckets, CMS targets, and the customer's
    own provider-pool accounts.

    **Three states per source, and they are three fields.** `status: ok` with an empty `items` is a
    *positive assertion* — the query ran across every tenant and this customer genuinely holds nothing
    of that kind. `status: forbidden` means the caller lacks that source's key (no count is disclosed).
    `status: unavailable` means the read **raised**, with the reason in `detail`. A source is never
    omitted, because dropping an unreadable one launders a blind zero into a short list that looks
    complete.

    Requires staff + `customer.view`; `provider_accounts` additionally needs `fleet.view`. Every read is
    audit-logged (`admin.customer.visibility.connected_accounts`).

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminVisibilityEnvelope | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> AdminVisibilityEnvelope | Error | None:
    """Every credential-bearing integration the customer holds (staff).

     ⚖️ Owner ruling 2026-09-01 — staff get full visibility of connected accounts, and **tokens stay in
    Vault**. Names, status, scope, last-used and a Vault **pointer** (`secret_ref` — a location, never a
    secret). No response field on this endpoint can carry a credential value.

    Seven registries are enumerated: driver credentials (`credential_connections`), BYO LLM keys, image-
    generation keys, the email sending provider, object-storage buckets, CMS targets, and the customer's
    own provider-pool accounts.

    **Three states per source, and they are three fields.** `status: ok` with an empty `items` is a
    *positive assertion* — the query ran across every tenant and this customer genuinely holds nothing
    of that kind. `status: forbidden` means the caller lacks that source's key (no count is disclosed).
    `status: unavailable` means the read **raised**, with the reason in `detail`. A source is never
    omitted, because dropping an unreadable one launders a blind zero into a short list that looks
    complete.

    Requires staff + `customer.view`; `provider_accounts` additionally needs `fleet.view`. Every read is
    audit-logged (`admin.customer.visibility.connected_accounts`).

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminVisibilityEnvelope | Error
    """

    return sync_detailed(
        org_id=org_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdminVisibilityEnvelope | Error]:
    """Every credential-bearing integration the customer holds (staff).

     ⚖️ Owner ruling 2026-09-01 — staff get full visibility of connected accounts, and **tokens stay in
    Vault**. Names, status, scope, last-used and a Vault **pointer** (`secret_ref` — a location, never a
    secret). No response field on this endpoint can carry a credential value.

    Seven registries are enumerated: driver credentials (`credential_connections`), BYO LLM keys, image-
    generation keys, the email sending provider, object-storage buckets, CMS targets, and the customer's
    own provider-pool accounts.

    **Three states per source, and they are three fields.** `status: ok` with an empty `items` is a
    *positive assertion* — the query ran across every tenant and this customer genuinely holds nothing
    of that kind. `status: forbidden` means the caller lacks that source's key (no count is disclosed).
    `status: unavailable` means the read **raised**, with the reason in `detail`. A source is never
    omitted, because dropping an unreadable one launders a blind zero into a short list that looks
    complete.

    Requires staff + `customer.view`; `provider_accounts` additionally needs `fleet.view`. Every read is
    audit-logged (`admin.customer.visibility.connected_accounts`).

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminVisibilityEnvelope | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> AdminVisibilityEnvelope | Error | None:
    """Every credential-bearing integration the customer holds (staff).

     ⚖️ Owner ruling 2026-09-01 — staff get full visibility of connected accounts, and **tokens stay in
    Vault**. Names, status, scope, last-used and a Vault **pointer** (`secret_ref` — a location, never a
    secret). No response field on this endpoint can carry a credential value.

    Seven registries are enumerated: driver credentials (`credential_connections`), BYO LLM keys, image-
    generation keys, the email sending provider, object-storage buckets, CMS targets, and the customer's
    own provider-pool accounts.

    **Three states per source, and they are three fields.** `status: ok` with an empty `items` is a
    *positive assertion* — the query ran across every tenant and this customer genuinely holds nothing
    of that kind. `status: forbidden` means the caller lacks that source's key (no count is disclosed).
    `status: unavailable` means the read **raised**, with the reason in `detail`. A source is never
    omitted, because dropping an unreadable one launders a blind zero into a short list that looks
    complete.

    Requires staff + `customer.view`; `provider_accounts` additionally needs `fleet.view`. Every read is
    audit-logged (`admin.customer.visibility.connected_accounts`).

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminVisibilityEnvelope | Error
    """

    return (
        await asyncio_detailed(
            org_id=org_id,
            client=client,
        )
    ).parsed
