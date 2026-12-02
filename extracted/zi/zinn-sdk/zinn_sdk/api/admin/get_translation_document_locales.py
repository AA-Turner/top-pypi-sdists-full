from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.translation_document_locale_list import TranslationDocumentLocaleList
from ...types import UNSET, Response


def _get_kwargs(
    *,
    object_ref: str,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["object_ref"] = object_ref

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/i18n/document-locales",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | TranslationDocumentLocaleList | None:
    if response.status_code == 200:
        response_200 = TranslationDocumentLocaleList.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | TranslationDocumentLocaleList]:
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
) -> Response[Error | TranslationDocumentLocaleList]:
    """One document across every locale (staff).

     *"Is the pricing page done in German?"* — answered from a screen, which until this existed required
    a `psql` session against production.

    `object_ref` is a query parameter rather than a path segment on purpose: an `object_ref` is
    `page:features/email`, carrying both a colon and a slash, which as a path parameter needs double-
    encoding that every client, proxy and `curl` invocation gets wrong differently.

    Requires staff + `translations.view`.

    Args:
        object_ref (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TranslationDocumentLocaleList]
    """

    kwargs = _get_kwargs(
        object_ref=object_ref,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    object_ref: str,
) -> Error | TranslationDocumentLocaleList | None:
    """One document across every locale (staff).

     *"Is the pricing page done in German?"* — answered from a screen, which until this existed required
    a `psql` session against production.

    `object_ref` is a query parameter rather than a path segment on purpose: an `object_ref` is
    `page:features/email`, carrying both a colon and a slash, which as a path parameter needs double-
    encoding that every client, proxy and `curl` invocation gets wrong differently.

    Requires staff + `translations.view`.

    Args:
        object_ref (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TranslationDocumentLocaleList
    """

    return sync_detailed(
        client=client,
        object_ref=object_ref,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    object_ref: str,
) -> Response[Error | TranslationDocumentLocaleList]:
    """One document across every locale (staff).

     *"Is the pricing page done in German?"* — answered from a screen, which until this existed required
    a `psql` session against production.

    `object_ref` is a query parameter rather than a path segment on purpose: an `object_ref` is
    `page:features/email`, carrying both a colon and a slash, which as a path parameter needs double-
    encoding that every client, proxy and `curl` invocation gets wrong differently.

    Requires staff + `translations.view`.

    Args:
        object_ref (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TranslationDocumentLocaleList]
    """

    kwargs = _get_kwargs(
        object_ref=object_ref,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    object_ref: str,
) -> Error | TranslationDocumentLocaleList | None:
    """One document across every locale (staff).

     *"Is the pricing page done in German?"* — answered from a screen, which until this existed required
    a `psql` session against production.

    `object_ref` is a query parameter rather than a path segment on purpose: an `object_ref` is
    `page:features/email`, carrying both a colon and a slash, which as a path parameter needs double-
    encoding that every client, proxy and `curl` invocation gets wrong differently.

    Requires staff + `translations.view`.

    Args:
        object_ref (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TranslationDocumentLocaleList
    """

    return (
        await asyncio_detailed(
            client=client,
            object_ref=object_ref,
        )
    ).parsed
