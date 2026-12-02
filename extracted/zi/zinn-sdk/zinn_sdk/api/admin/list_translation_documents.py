from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.translation_document_list import TranslationDocumentList
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    object_ref_prefix: str | Unset = UNSET,
    q: str | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 200,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["object_ref_prefix"] = object_ref_prefix

    params["q"] = q

    params["cursor"] = cursor

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/i18n/documents",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | TranslationDocumentList | None:
    if response.status_code == 200:
        response_200 = TranslationDocumentList.from_dict(response.json())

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
) -> Response[Error | TranslationDocumentList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    object_ref_prefix: str | Unset = UNSET,
    q: str | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 200,
) -> Response[Error | TranslationDocumentList]:
    """Per-document translation coverage (staff).

     *"Which documents are behind, and in how many languages?"* — the question the Translation Status
    screen could not ask.

    The drill-down that existed (`listTranslationFailures`) answers a different question and looks like
    this one: it returns **only `failed` rows**. On an estate where the pipeline is healthy — measured
    2026-08-05: 662,739 up-to-date and **0 failed** — it is an empty table, which reads as "nothing to
    see" and is indistinguishable from "this screen cannot see it". Sixty marketing pages were 95%
    translated and served to nobody the whole time.

    `locales_served` is reported beside `locales_complete` precisely because those two differ where the
    problem is.

    Keyset-paged on `object_ref` (`limit`, default 200, at most 500; `cursor` from `page.next_cursor`).
    It used to return every matching document and `422` over 500, on the belief that the corpus was a
    screenful; it grew to 6,846 documents (product-site copy, listings, KB articles, notifications), so
    the unfiltered list was a permanent refusal (D91448). `kinds` lists every document family (`page:`,
    `listing:`, `dashboard` ...) with its size, so a client builds its filter from what exists rather
    than a typed list.

    Requires staff + `translations.view`.

    Args:
        object_ref_prefix (str | Unset):
        q (str | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 200.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TranslationDocumentList]
    """

    kwargs = _get_kwargs(
        object_ref_prefix=object_ref_prefix,
        q=q,
        cursor=cursor,
        limit=limit,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    object_ref_prefix: str | Unset = UNSET,
    q: str | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 200,
) -> Error | TranslationDocumentList | None:
    """Per-document translation coverage (staff).

     *"Which documents are behind, and in how many languages?"* — the question the Translation Status
    screen could not ask.

    The drill-down that existed (`listTranslationFailures`) answers a different question and looks like
    this one: it returns **only `failed` rows**. On an estate where the pipeline is healthy — measured
    2026-08-05: 662,739 up-to-date and **0 failed** — it is an empty table, which reads as "nothing to
    see" and is indistinguishable from "this screen cannot see it". Sixty marketing pages were 95%
    translated and served to nobody the whole time.

    `locales_served` is reported beside `locales_complete` precisely because those two differ where the
    problem is.

    Keyset-paged on `object_ref` (`limit`, default 200, at most 500; `cursor` from `page.next_cursor`).
    It used to return every matching document and `422` over 500, on the belief that the corpus was a
    screenful; it grew to 6,846 documents (product-site copy, listings, KB articles, notifications), so
    the unfiltered list was a permanent refusal (D91448). `kinds` lists every document family (`page:`,
    `listing:`, `dashboard` ...) with its size, so a client builds its filter from what exists rather
    than a typed list.

    Requires staff + `translations.view`.

    Args:
        object_ref_prefix (str | Unset):
        q (str | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 200.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TranslationDocumentList
    """

    return sync_detailed(
        client=client,
        object_ref_prefix=object_ref_prefix,
        q=q,
        cursor=cursor,
        limit=limit,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    object_ref_prefix: str | Unset = UNSET,
    q: str | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 200,
) -> Response[Error | TranslationDocumentList]:
    """Per-document translation coverage (staff).

     *"Which documents are behind, and in how many languages?"* — the question the Translation Status
    screen could not ask.

    The drill-down that existed (`listTranslationFailures`) answers a different question and looks like
    this one: it returns **only `failed` rows**. On an estate where the pipeline is healthy — measured
    2026-08-05: 662,739 up-to-date and **0 failed** — it is an empty table, which reads as "nothing to
    see" and is indistinguishable from "this screen cannot see it". Sixty marketing pages were 95%
    translated and served to nobody the whole time.

    `locales_served` is reported beside `locales_complete` precisely because those two differ where the
    problem is.

    Keyset-paged on `object_ref` (`limit`, default 200, at most 500; `cursor` from `page.next_cursor`).
    It used to return every matching document and `422` over 500, on the belief that the corpus was a
    screenful; it grew to 6,846 documents (product-site copy, listings, KB articles, notifications), so
    the unfiltered list was a permanent refusal (D91448). `kinds` lists every document family (`page:`,
    `listing:`, `dashboard` ...) with its size, so a client builds its filter from what exists rather
    than a typed list.

    Requires staff + `translations.view`.

    Args:
        object_ref_prefix (str | Unset):
        q (str | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 200.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TranslationDocumentList]
    """

    kwargs = _get_kwargs(
        object_ref_prefix=object_ref_prefix,
        q=q,
        cursor=cursor,
        limit=limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    object_ref_prefix: str | Unset = UNSET,
    q: str | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 200,
) -> Error | TranslationDocumentList | None:
    """Per-document translation coverage (staff).

     *"Which documents are behind, and in how many languages?"* — the question the Translation Status
    screen could not ask.

    The drill-down that existed (`listTranslationFailures`) answers a different question and looks like
    this one: it returns **only `failed` rows**. On an estate where the pipeline is healthy — measured
    2026-08-05: 662,739 up-to-date and **0 failed** — it is an empty table, which reads as "nothing to
    see" and is indistinguishable from "this screen cannot see it". Sixty marketing pages were 95%
    translated and served to nobody the whole time.

    `locales_served` is reported beside `locales_complete` precisely because those two differ where the
    problem is.

    Keyset-paged on `object_ref` (`limit`, default 200, at most 500; `cursor` from `page.next_cursor`).
    It used to return every matching document and `422` over 500, on the belief that the corpus was a
    screenful; it grew to 6,846 documents (product-site copy, listings, KB articles, notifications), so
    the unfiltered list was a permanent refusal (D91448). `kinds` lists every document family (`page:`,
    `listing:`, `dashboard` ...) with its size, so a client builds its filter from what exists rather
    than a typed list.

    Requires staff + `translations.view`.

    Args:
        object_ref_prefix (str | Unset):
        q (str | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 200.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TranslationDocumentList
    """

    return (
        await asyncio_detailed(
            client=client,
            object_ref_prefix=object_ref_prefix,
            q=q,
            cursor=cursor,
            limit=limit,
        )
    ).parsed
