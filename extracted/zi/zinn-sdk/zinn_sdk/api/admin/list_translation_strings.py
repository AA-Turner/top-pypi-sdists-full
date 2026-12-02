from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.translation_string_list import TranslationStringList
from ...types import UNSET, Response


def _get_kwargs(
    *,
    object_ref: str,
    locale: str,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["object_ref"] = object_ref

    params["locale"] = locale

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/i18n/strings",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | TranslationStringList | None:
    if response.status_code == 200:
        response_200 = TranslationStringList.from_dict(response.json())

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

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | TranslationStringList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    object_ref: str,
    locale: str,
) -> Response[Error | TranslationStringList]:
    """One document in one locale, string by string, English beside it (staff).

     The estate could list documents, and locales within a document, and rows already queued for a human
    — and had no way to look at **what a locale actually says**. So a wrong translation could only be
    reported by someone who already knew its row id, which means by nobody: the person who spots one is
    reading the product and has the sentence, not a UUID. This is the screen `reportWrongTranslation` is
    pressed from.

    Reading the published text beside its English is what makes an error obvious. Two of this platform's
    own strings were caught this way: German rendered *"Our platform plugin"* as `Platten-Plugin` —
    plate plugin — while the sibling string with the same English noun phrase was correct.

    `locale` is required. *"Every locale of this document"* is `getTranslationDocumentLocales`, which
    answers in counts; this answers in sentences, and a hundred-string document across 58 locales is
    5,800 rows nobody asked for.

    Requires staff + `translations.view`.

    Args:
        object_ref (str):
        locale (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TranslationStringList]
    """

    kwargs = _get_kwargs(
        object_ref=object_ref,
        locale=locale,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    object_ref: str,
    locale: str,
) -> Error | TranslationStringList | None:
    """One document in one locale, string by string, English beside it (staff).

     The estate could list documents, and locales within a document, and rows already queued for a human
    — and had no way to look at **what a locale actually says**. So a wrong translation could only be
    reported by someone who already knew its row id, which means by nobody: the person who spots one is
    reading the product and has the sentence, not a UUID. This is the screen `reportWrongTranslation` is
    pressed from.

    Reading the published text beside its English is what makes an error obvious. Two of this platform's
    own strings were caught this way: German rendered *"Our platform plugin"* as `Platten-Plugin` —
    plate plugin — while the sibling string with the same English noun phrase was correct.

    `locale` is required. *"Every locale of this document"* is `getTranslationDocumentLocales`, which
    answers in counts; this answers in sentences, and a hundred-string document across 58 locales is
    5,800 rows nobody asked for.

    Requires staff + `translations.view`.

    Args:
        object_ref (str):
        locale (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TranslationStringList
    """

    return sync_detailed(
        client=client,
        object_ref=object_ref,
        locale=locale,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    object_ref: str,
    locale: str,
) -> Response[Error | TranslationStringList]:
    """One document in one locale, string by string, English beside it (staff).

     The estate could list documents, and locales within a document, and rows already queued for a human
    — and had no way to look at **what a locale actually says**. So a wrong translation could only be
    reported by someone who already knew its row id, which means by nobody: the person who spots one is
    reading the product and has the sentence, not a UUID. This is the screen `reportWrongTranslation` is
    pressed from.

    Reading the published text beside its English is what makes an error obvious. Two of this platform's
    own strings were caught this way: German rendered *"Our platform plugin"* as `Platten-Plugin` —
    plate plugin — while the sibling string with the same English noun phrase was correct.

    `locale` is required. *"Every locale of this document"* is `getTranslationDocumentLocales`, which
    answers in counts; this answers in sentences, and a hundred-string document across 58 locales is
    5,800 rows nobody asked for.

    Requires staff + `translations.view`.

    Args:
        object_ref (str):
        locale (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TranslationStringList]
    """

    kwargs = _get_kwargs(
        object_ref=object_ref,
        locale=locale,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    object_ref: str,
    locale: str,
) -> Error | TranslationStringList | None:
    """One document in one locale, string by string, English beside it (staff).

     The estate could list documents, and locales within a document, and rows already queued for a human
    — and had no way to look at **what a locale actually says**. So a wrong translation could only be
    reported by someone who already knew its row id, which means by nobody: the person who spots one is
    reading the product and has the sentence, not a UUID. This is the screen `reportWrongTranslation` is
    pressed from.

    Reading the published text beside its English is what makes an error obvious. Two of this platform's
    own strings were caught this way: German rendered *"Our platform plugin"* as `Platten-Plugin` —
    plate plugin — while the sibling string with the same English noun phrase was correct.

    `locale` is required. *"Every locale of this document"* is `getTranslationDocumentLocales`, which
    answers in counts; this answers in sentences, and a hundred-string document across 58 locales is
    5,800 rows nobody asked for.

    Requires staff + `translations.view`.

    Args:
        object_ref (str):
        locale (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TranslationStringList
    """

    return (
        await asyncio_detailed(
            client=client,
            object_ref=object_ref,
            locale=locale,
        )
    ).parsed
