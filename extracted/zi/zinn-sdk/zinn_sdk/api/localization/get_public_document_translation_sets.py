from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.public_document_translation_set import PublicDocumentTranslationSet
from ...types import UNSET, Response, Unset


def _get_kwargs(
    locale: str,
    *,
    object_ref: list[str],
    x_zinn_build_token: str | Unset = UNSET,
    if_none_match: str | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(x_zinn_build_token, Unset):
        headers["X-Zinn-Build-Token"] = str(x_zinn_build_token)

    if not isinstance(if_none_match, Unset):
        headers["If-None-Match"] = str(if_none_match)

    params: dict[str, Any] = {}

    json_object_ref = object_ref

    params["object_ref"] = json_object_ref

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/i18n/document-sets/{locale}".format(
            locale=quote(str(locale), safe=""),
        ),
        "params": params,
    }

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | Error | PublicDocumentTranslationSet | None:
    if response.status_code == 200:
        response_200 = PublicDocumentTranslationSet.from_dict(response.json())

        return response_200

    if response.status_code == 304:
        response_304 = cast(Any, None)
        return response_304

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
) -> Response[Any | Error | PublicDocumentTranslationSet]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    locale: str,
    *,
    client: AuthenticatedClient | Client,
    object_ref: list[str],
    x_zinn_build_token: str | Unset = UNSET,
    if_none_match: str | Unset = UNSET,
) -> Response[Any | Error | PublicDocumentTranslationSet]:
    """Get several marketing documents' finished translations in one call.

     The **batched** form of `getPublicDocumentTranslations`: name up to 50 documents with a repeated
    `object_ref`, get all of their finished translations in one round trip.

    **Why it exists (D13732).** `marketplace-web` prerenders every (locale × page) route, and asking for
    one document at a time cost 100 documents × 58 locales = **5,800** requests per prerender pass —
    about 23,200 per build once `next build`'s worker processes are counted, against a 600/min budget.
    Measured in one 20-minute build window on the live engine: **38,322 × `429` against 20,142 served —
    65% of the build's document fetches refused**, each one silently degrading a freshly deployed page
    to the copy committed in `content/site/`. Batched, a locale costs `ceil(100/50)` = **2** calls, so a
    whole build is ~464 requests.

    **⛔ The remedy is a bulk read, never a bigger limit** (CLAUDE.md §2.10). The call count is
    `ceil(documents/50)`, so it does not move when marketing pages are added — a raised limit would have
    to be re-derived on the next content push.

    **⛔ `object_ref` is required and bounded at 50.** One locale's whole `page` surface is ~7,879
    entries; an unbounded read of it on a public URL is the thing this parameter exists to prevent, and
    a batch is not an exemption from that.

    **A document with no finished translations is present and empty, never omitted** — a caller cannot
    otherwise distinguish "nothing translated yet" from "I forgot to ask for it", and the second
    silently serves English.

    **Public and non-tenant**, **`up_to_date` only**, and cacheable with a strong `ETag` plus `Cache-
    Control: public, max-age=300, stale-while-revalidate=86400` — all for the same reasons as the
    single-document read.

    Args:
        locale (str): BCP-47 / ISO locale code from the language registry (docs/28). Example: en.
        object_ref (list[str]):
        x_zinn_build_token (str | Unset):
        if_none_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error | PublicDocumentTranslationSet]
    """

    kwargs = _get_kwargs(
        locale=locale,
        object_ref=object_ref,
        x_zinn_build_token=x_zinn_build_token,
        if_none_match=if_none_match,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    locale: str,
    *,
    client: AuthenticatedClient | Client,
    object_ref: list[str],
    x_zinn_build_token: str | Unset = UNSET,
    if_none_match: str | Unset = UNSET,
) -> Any | Error | PublicDocumentTranslationSet | None:
    """Get several marketing documents' finished translations in one call.

     The **batched** form of `getPublicDocumentTranslations`: name up to 50 documents with a repeated
    `object_ref`, get all of their finished translations in one round trip.

    **Why it exists (D13732).** `marketplace-web` prerenders every (locale × page) route, and asking for
    one document at a time cost 100 documents × 58 locales = **5,800** requests per prerender pass —
    about 23,200 per build once `next build`'s worker processes are counted, against a 600/min budget.
    Measured in one 20-minute build window on the live engine: **38,322 × `429` against 20,142 served —
    65% of the build's document fetches refused**, each one silently degrading a freshly deployed page
    to the copy committed in `content/site/`. Batched, a locale costs `ceil(100/50)` = **2** calls, so a
    whole build is ~464 requests.

    **⛔ The remedy is a bulk read, never a bigger limit** (CLAUDE.md §2.10). The call count is
    `ceil(documents/50)`, so it does not move when marketing pages are added — a raised limit would have
    to be re-derived on the next content push.

    **⛔ `object_ref` is required and bounded at 50.** One locale's whole `page` surface is ~7,879
    entries; an unbounded read of it on a public URL is the thing this parameter exists to prevent, and
    a batch is not an exemption from that.

    **A document with no finished translations is present and empty, never omitted** — a caller cannot
    otherwise distinguish "nothing translated yet" from "I forgot to ask for it", and the second
    silently serves English.

    **Public and non-tenant**, **`up_to_date` only**, and cacheable with a strong `ETag` plus `Cache-
    Control: public, max-age=300, stale-while-revalidate=86400` — all for the same reasons as the
    single-document read.

    Args:
        locale (str): BCP-47 / ISO locale code from the language registry (docs/28). Example: en.
        object_ref (list[str]):
        x_zinn_build_token (str | Unset):
        if_none_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error | PublicDocumentTranslationSet
    """

    return sync_detailed(
        locale=locale,
        client=client,
        object_ref=object_ref,
        x_zinn_build_token=x_zinn_build_token,
        if_none_match=if_none_match,
    ).parsed


async def asyncio_detailed(
    locale: str,
    *,
    client: AuthenticatedClient | Client,
    object_ref: list[str],
    x_zinn_build_token: str | Unset = UNSET,
    if_none_match: str | Unset = UNSET,
) -> Response[Any | Error | PublicDocumentTranslationSet]:
    """Get several marketing documents' finished translations in one call.

     The **batched** form of `getPublicDocumentTranslations`: name up to 50 documents with a repeated
    `object_ref`, get all of their finished translations in one round trip.

    **Why it exists (D13732).** `marketplace-web` prerenders every (locale × page) route, and asking for
    one document at a time cost 100 documents × 58 locales = **5,800** requests per prerender pass —
    about 23,200 per build once `next build`'s worker processes are counted, against a 600/min budget.
    Measured in one 20-minute build window on the live engine: **38,322 × `429` against 20,142 served —
    65% of the build's document fetches refused**, each one silently degrading a freshly deployed page
    to the copy committed in `content/site/`. Batched, a locale costs `ceil(100/50)` = **2** calls, so a
    whole build is ~464 requests.

    **⛔ The remedy is a bulk read, never a bigger limit** (CLAUDE.md §2.10). The call count is
    `ceil(documents/50)`, so it does not move when marketing pages are added — a raised limit would have
    to be re-derived on the next content push.

    **⛔ `object_ref` is required and bounded at 50.** One locale's whole `page` surface is ~7,879
    entries; an unbounded read of it on a public URL is the thing this parameter exists to prevent, and
    a batch is not an exemption from that.

    **A document with no finished translations is present and empty, never omitted** — a caller cannot
    otherwise distinguish "nothing translated yet" from "I forgot to ask for it", and the second
    silently serves English.

    **Public and non-tenant**, **`up_to_date` only**, and cacheable with a strong `ETag` plus `Cache-
    Control: public, max-age=300, stale-while-revalidate=86400` — all for the same reasons as the
    single-document read.

    Args:
        locale (str): BCP-47 / ISO locale code from the language registry (docs/28). Example: en.
        object_ref (list[str]):
        x_zinn_build_token (str | Unset):
        if_none_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error | PublicDocumentTranslationSet]
    """

    kwargs = _get_kwargs(
        locale=locale,
        object_ref=object_ref,
        x_zinn_build_token=x_zinn_build_token,
        if_none_match=if_none_match,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    locale: str,
    *,
    client: AuthenticatedClient | Client,
    object_ref: list[str],
    x_zinn_build_token: str | Unset = UNSET,
    if_none_match: str | Unset = UNSET,
) -> Any | Error | PublicDocumentTranslationSet | None:
    """Get several marketing documents' finished translations in one call.

     The **batched** form of `getPublicDocumentTranslations`: name up to 50 documents with a repeated
    `object_ref`, get all of their finished translations in one round trip.

    **Why it exists (D13732).** `marketplace-web` prerenders every (locale × page) route, and asking for
    one document at a time cost 100 documents × 58 locales = **5,800** requests per prerender pass —
    about 23,200 per build once `next build`'s worker processes are counted, against a 600/min budget.
    Measured in one 20-minute build window on the live engine: **38,322 × `429` against 20,142 served —
    65% of the build's document fetches refused**, each one silently degrading a freshly deployed page
    to the copy committed in `content/site/`. Batched, a locale costs `ceil(100/50)` = **2** calls, so a
    whole build is ~464 requests.

    **⛔ The remedy is a bulk read, never a bigger limit** (CLAUDE.md §2.10). The call count is
    `ceil(documents/50)`, so it does not move when marketing pages are added — a raised limit would have
    to be re-derived on the next content push.

    **⛔ `object_ref` is required and bounded at 50.** One locale's whole `page` surface is ~7,879
    entries; an unbounded read of it on a public URL is the thing this parameter exists to prevent, and
    a batch is not an exemption from that.

    **A document with no finished translations is present and empty, never omitted** — a caller cannot
    otherwise distinguish "nothing translated yet" from "I forgot to ask for it", and the second
    silently serves English.

    **Public and non-tenant**, **`up_to_date` only**, and cacheable with a strong `ETag` plus `Cache-
    Control: public, max-age=300, stale-while-revalidate=86400` — all for the same reasons as the
    single-document read.

    Args:
        locale (str): BCP-47 / ISO locale code from the language registry (docs/28). Example: en.
        object_ref (list[str]):
        x_zinn_build_token (str | Unset):
        if_none_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error | PublicDocumentTranslationSet
    """

    return (
        await asyncio_detailed(
            locale=locale,
            client=client,
            object_ref=object_ref,
            x_zinn_build_token=x_zinn_build_token,
            if_none_match=if_none_match,
        )
    ).parsed
