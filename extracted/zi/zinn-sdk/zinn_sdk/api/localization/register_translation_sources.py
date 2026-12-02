from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.translation_source_batch import TranslationSourceBatch
from ...models.translation_source_batch_result import TranslationSourceBatchResult
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: TranslationSourceBatch,
    idempotency_key: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(idempotency_key, Unset):
        headers["Idempotency-Key"] = str(idempotency_key)

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/i18n/sources",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | TranslationSourceBatchResult | None:
    if response.status_code == 200:
        response_200 = TranslationSourceBatchResult.from_dict(response.json())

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
) -> Response[Error | TranslationSourceBatchResult]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: TranslationSourceBatch,
    idempotency_key: UUID | Unset = UNSET,
) -> Response[Error | TranslationSourceBatchResult]:
    """Register translatable source fields (batch).

     Registers (or updates) source fields for auto-translation into every enabled locale (CLAUDE.md
    §2.19, docs/28). Each item is keyed by `(surface, object_ref, field)` within the calling
    organization; the org is taken from the credential and can never be set from the body.

    **Batched by design.** One CMS page save touches on the order of 150 translatable fields (body
    blocks, meta title/description, OpenGraph, JSON-LD text, alt text, breadcrumb labels, the slug). A
    per-field request would turn a single editorial save into 150 round-trips, so the endpoint takes up
    to 200 items per call; more than that is a `422` asking the caller to split the batch.

    **Intrinsically idempotent — an `Idempotency-Key` is accepted but not needed.** Registration is
    keyed on a SHA-256 of the source text: when the content hash is unchanged the call is a complete no-
    op (nothing is marked stale, no re-translation event is emitted, `changed` comes back `false`).
    Replaying the same batch therefore costs nothing and changes nothing, so unlike every other unsafe
    endpoint here this one needs no replay protection to be safe. The header is still accepted so that
    clients and generated SDKs can send it uniformly across all writes.

    Translation runs asynchronously afterwards — a successful response means the source is recorded and
    (if it changed) queued, never that any locale is translated yet. Poll `GET
    /v1/i18n/bundles/{locale}` or watch the `translation.completed` events.

    Args:
        idempotency_key (UUID | Unset):
        body (TranslationSourceBatch): A batch must register something, retire something, or both.
            A body with neither `items` nor a prune is a `422`: it would otherwise answer `200` with
            an empty result list, which is a reassuring success for a request that did nothing and is
            indistinguishable from a batch whose items were lost in transit (§2.44).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TranslationSourceBatchResult]
    """

    kwargs = _get_kwargs(
        body=body,
        idempotency_key=idempotency_key,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: TranslationSourceBatch,
    idempotency_key: UUID | Unset = UNSET,
) -> Error | TranslationSourceBatchResult | None:
    """Register translatable source fields (batch).

     Registers (or updates) source fields for auto-translation into every enabled locale (CLAUDE.md
    §2.19, docs/28). Each item is keyed by `(surface, object_ref, field)` within the calling
    organization; the org is taken from the credential and can never be set from the body.

    **Batched by design.** One CMS page save touches on the order of 150 translatable fields (body
    blocks, meta title/description, OpenGraph, JSON-LD text, alt text, breadcrumb labels, the slug). A
    per-field request would turn a single editorial save into 150 round-trips, so the endpoint takes up
    to 200 items per call; more than that is a `422` asking the caller to split the batch.

    **Intrinsically idempotent — an `Idempotency-Key` is accepted but not needed.** Registration is
    keyed on a SHA-256 of the source text: when the content hash is unchanged the call is a complete no-
    op (nothing is marked stale, no re-translation event is emitted, `changed` comes back `false`).
    Replaying the same batch therefore costs nothing and changes nothing, so unlike every other unsafe
    endpoint here this one needs no replay protection to be safe. The header is still accepted so that
    clients and generated SDKs can send it uniformly across all writes.

    Translation runs asynchronously afterwards — a successful response means the source is recorded and
    (if it changed) queued, never that any locale is translated yet. Poll `GET
    /v1/i18n/bundles/{locale}` or watch the `translation.completed` events.

    Args:
        idempotency_key (UUID | Unset):
        body (TranslationSourceBatch): A batch must register something, retire something, or both.
            A body with neither `items` nor a prune is a `422`: it would otherwise answer `200` with
            an empty result list, which is a reassuring success for a request that did nothing and is
            indistinguishable from a batch whose items were lost in transit (§2.44).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TranslationSourceBatchResult
    """

    return sync_detailed(
        client=client,
        body=body,
        idempotency_key=idempotency_key,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: TranslationSourceBatch,
    idempotency_key: UUID | Unset = UNSET,
) -> Response[Error | TranslationSourceBatchResult]:
    """Register translatable source fields (batch).

     Registers (or updates) source fields for auto-translation into every enabled locale (CLAUDE.md
    §2.19, docs/28). Each item is keyed by `(surface, object_ref, field)` within the calling
    organization; the org is taken from the credential and can never be set from the body.

    **Batched by design.** One CMS page save touches on the order of 150 translatable fields (body
    blocks, meta title/description, OpenGraph, JSON-LD text, alt text, breadcrumb labels, the slug). A
    per-field request would turn a single editorial save into 150 round-trips, so the endpoint takes up
    to 200 items per call; more than that is a `422` asking the caller to split the batch.

    **Intrinsically idempotent — an `Idempotency-Key` is accepted but not needed.** Registration is
    keyed on a SHA-256 of the source text: when the content hash is unchanged the call is a complete no-
    op (nothing is marked stale, no re-translation event is emitted, `changed` comes back `false`).
    Replaying the same batch therefore costs nothing and changes nothing, so unlike every other unsafe
    endpoint here this one needs no replay protection to be safe. The header is still accepted so that
    clients and generated SDKs can send it uniformly across all writes.

    Translation runs asynchronously afterwards — a successful response means the source is recorded and
    (if it changed) queued, never that any locale is translated yet. Poll `GET
    /v1/i18n/bundles/{locale}` or watch the `translation.completed` events.

    Args:
        idempotency_key (UUID | Unset):
        body (TranslationSourceBatch): A batch must register something, retire something, or both.
            A body with neither `items` nor a prune is a `422`: it would otherwise answer `200` with
            an empty result list, which is a reassuring success for a request that did nothing and is
            indistinguishable from a batch whose items were lost in transit (§2.44).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TranslationSourceBatchResult]
    """

    kwargs = _get_kwargs(
        body=body,
        idempotency_key=idempotency_key,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: TranslationSourceBatch,
    idempotency_key: UUID | Unset = UNSET,
) -> Error | TranslationSourceBatchResult | None:
    """Register translatable source fields (batch).

     Registers (or updates) source fields for auto-translation into every enabled locale (CLAUDE.md
    §2.19, docs/28). Each item is keyed by `(surface, object_ref, field)` within the calling
    organization; the org is taken from the credential and can never be set from the body.

    **Batched by design.** One CMS page save touches on the order of 150 translatable fields (body
    blocks, meta title/description, OpenGraph, JSON-LD text, alt text, breadcrumb labels, the slug). A
    per-field request would turn a single editorial save into 150 round-trips, so the endpoint takes up
    to 200 items per call; more than that is a `422` asking the caller to split the batch.

    **Intrinsically idempotent — an `Idempotency-Key` is accepted but not needed.** Registration is
    keyed on a SHA-256 of the source text: when the content hash is unchanged the call is a complete no-
    op (nothing is marked stale, no re-translation event is emitted, `changed` comes back `false`).
    Replaying the same batch therefore costs nothing and changes nothing, so unlike every other unsafe
    endpoint here this one needs no replay protection to be safe. The header is still accepted so that
    clients and generated SDKs can send it uniformly across all writes.

    Translation runs asynchronously afterwards — a successful response means the source is recorded and
    (if it changed) queued, never that any locale is translated yet. Poll `GET
    /v1/i18n/bundles/{locale}` or watch the `translation.completed` events.

    Args:
        idempotency_key (UUID | Unset):
        body (TranslationSourceBatch): A batch must register something, retire something, or both.
            A body with neither `items` nor a prune is a `422`: it would otherwise answer `200` with
            an empty result list, which is a reassuring success for a request that did nothing and is
            indistinguishable from a batch whose items were lost in transit (§2.44).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TranslationSourceBatchResult
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            idempotency_key=idempotency_key,
        )
    ).parsed
