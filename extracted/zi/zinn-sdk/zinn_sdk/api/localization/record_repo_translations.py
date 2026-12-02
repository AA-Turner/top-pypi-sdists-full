from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.record_repo_translations_body import RecordRepoTranslationsBody
from ...models.record_repo_translations_response_200 import RecordRepoTranslationsResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: RecordRepoTranslationsBody,
    idempotency_key: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(idempotency_key, Unset):
        headers["Idempotency-Key"] = str(idempotency_key)

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/i18n/repo-translations",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | RecordRepoTranslationsResponse200 | None:
    if response.status_code == 200:
        response_200 = RecordRepoTranslationsResponse200.from_dict(response.json())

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
) -> Response[Error | RecordRepoTranslationsResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: RecordRepoTranslationsBody,
    idempotency_key: UUID | Unset = UNSET,
) -> Response[Error | RecordRepoTranslationsResponse200]:
    """Record translations the repository committed (batch).

     i18n fix A (2026-10-16): when a lane commits a translation into the repository after the engine
    translated the SAME English, the repository's copy wins, and the export (`scripts/i18n-sync.mjs
    export`) hands it back here so the engine and the repo hold one truth. Each item is accepted only
    while `source_hash` still equals the string's current English hash; an item whose English moved on
    (`stale`) or whose string is unknown (`missing`) is reported and left alone, so a changed source
    keeps re-translating through the ordinary batched pipeline (CLAUDE.md §2.19). An accepted row is
    `up_to_date`, its `translated_at` is now, and it is attributed `repo` — indistinguishable from any
    other translation to every consumer. Idempotent: the same text again changes nothing. An item whose
    text drops a required term rendering for its locale (`engine/engine/i18n/term_renderings.py`, e.g.
    de "Zinn® Managed WordPress") is `refused` and left alone: a pin outranks the repository, exactly as
    it outranks a new machine answer.

    Args:
        idempotency_key (UUID | Unset):
        body (RecordRepoTranslationsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RecordRepoTranslationsResponse200]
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
    body: RecordRepoTranslationsBody,
    idempotency_key: UUID | Unset = UNSET,
) -> Error | RecordRepoTranslationsResponse200 | None:
    """Record translations the repository committed (batch).

     i18n fix A (2026-10-16): when a lane commits a translation into the repository after the engine
    translated the SAME English, the repository's copy wins, and the export (`scripts/i18n-sync.mjs
    export`) hands it back here so the engine and the repo hold one truth. Each item is accepted only
    while `source_hash` still equals the string's current English hash; an item whose English moved on
    (`stale`) or whose string is unknown (`missing`) is reported and left alone, so a changed source
    keeps re-translating through the ordinary batched pipeline (CLAUDE.md §2.19). An accepted row is
    `up_to_date`, its `translated_at` is now, and it is attributed `repo` — indistinguishable from any
    other translation to every consumer. Idempotent: the same text again changes nothing. An item whose
    text drops a required term rendering for its locale (`engine/engine/i18n/term_renderings.py`, e.g.
    de "Zinn® Managed WordPress") is `refused` and left alone: a pin outranks the repository, exactly as
    it outranks a new machine answer.

    Args:
        idempotency_key (UUID | Unset):
        body (RecordRepoTranslationsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RecordRepoTranslationsResponse200
    """

    return sync_detailed(
        client=client,
        body=body,
        idempotency_key=idempotency_key,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: RecordRepoTranslationsBody,
    idempotency_key: UUID | Unset = UNSET,
) -> Response[Error | RecordRepoTranslationsResponse200]:
    """Record translations the repository committed (batch).

     i18n fix A (2026-10-16): when a lane commits a translation into the repository after the engine
    translated the SAME English, the repository's copy wins, and the export (`scripts/i18n-sync.mjs
    export`) hands it back here so the engine and the repo hold one truth. Each item is accepted only
    while `source_hash` still equals the string's current English hash; an item whose English moved on
    (`stale`) or whose string is unknown (`missing`) is reported and left alone, so a changed source
    keeps re-translating through the ordinary batched pipeline (CLAUDE.md §2.19). An accepted row is
    `up_to_date`, its `translated_at` is now, and it is attributed `repo` — indistinguishable from any
    other translation to every consumer. Idempotent: the same text again changes nothing. An item whose
    text drops a required term rendering for its locale (`engine/engine/i18n/term_renderings.py`, e.g.
    de "Zinn® Managed WordPress") is `refused` and left alone: a pin outranks the repository, exactly as
    it outranks a new machine answer.

    Args:
        idempotency_key (UUID | Unset):
        body (RecordRepoTranslationsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RecordRepoTranslationsResponse200]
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
    body: RecordRepoTranslationsBody,
    idempotency_key: UUID | Unset = UNSET,
) -> Error | RecordRepoTranslationsResponse200 | None:
    """Record translations the repository committed (batch).

     i18n fix A (2026-10-16): when a lane commits a translation into the repository after the engine
    translated the SAME English, the repository's copy wins, and the export (`scripts/i18n-sync.mjs
    export`) hands it back here so the engine and the repo hold one truth. Each item is accepted only
    while `source_hash` still equals the string's current English hash; an item whose English moved on
    (`stale`) or whose string is unknown (`missing`) is reported and left alone, so a changed source
    keeps re-translating through the ordinary batched pipeline (CLAUDE.md §2.19). An accepted row is
    `up_to_date`, its `translated_at` is now, and it is attributed `repo` — indistinguishable from any
    other translation to every consumer. Idempotent: the same text again changes nothing. An item whose
    text drops a required term rendering for its locale (`engine/engine/i18n/term_renderings.py`, e.g.
    de "Zinn® Managed WordPress") is `refused` and left alone: a pin outranks the repository, exactly as
    it outranks a new machine answer.

    Args:
        idempotency_key (UUID | Unset):
        body (RecordRepoTranslationsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RecordRepoTranslationsResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            idempotency_key=idempotency_key,
        )
    ).parsed
