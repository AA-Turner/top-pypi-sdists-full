from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.translation_failure_page import TranslationFailurePage
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    locale: str | Unset = UNSET,
    surface: str | Unset = UNSET,
    reason: str | Unset = UNSET,
    object_ref: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["cursor"] = cursor

    params["limit"] = limit

    params["locale"] = locale

    params["surface"] = surface

    params["reason"] = reason

    params["object_ref"] = object_ref

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/i18n/failures",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | TranslationFailurePage | None:
    if response.status_code == 200:
        response_200 = TranslationFailurePage.from_dict(response.json())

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
) -> Response[Error | TranslationFailurePage]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    locale: str | Unset = UNSET,
    surface: str | Unset = UNSET,
    reason: str | Unset = UNSET,
    object_ref: str | Unset = UNSET,
) -> Response[Error | TranslationFailurePage]:
    """Every translation that failed, with the reason (staff).

     The drill-down behind the coverage matrix's `failed` count. One row per (string, locale) that
    errored, carrying the **source text** and the **exact error** — enough to decide what to do without
    opening a database.

    Also lists rows PARKED after three consecutive content refusals (`parked: true`, review reason
    `repeated_rejection`) — failures that have stopped retrying, so a fix to the check or the glossary
    has a retry button to press (Q85).

    Cursor-paginated, unlike the glossary: a bad deploy or a provider outage can fail tens of thousands
    of rows at once, and this is the screen you would open precisely then.

    Filter with `locale`, `surface` and `reason`. `reason` is a substring match on the stored error, so
    `?reason=byte-identical` isolates the passthrough class — the one a glossary entry fixes — from
    genuine provider errors, which is the first question worth asking about any batch of failures.

    Requires staff + `translations.view`.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        locale (str | Unset):
        surface (str | Unset):
        reason (str | Unset):
        object_ref (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TranslationFailurePage]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
        locale=locale,
        surface=surface,
        reason=reason,
        object_ref=object_ref,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    locale: str | Unset = UNSET,
    surface: str | Unset = UNSET,
    reason: str | Unset = UNSET,
    object_ref: str | Unset = UNSET,
) -> Error | TranslationFailurePage | None:
    """Every translation that failed, with the reason (staff).

     The drill-down behind the coverage matrix's `failed` count. One row per (string, locale) that
    errored, carrying the **source text** and the **exact error** — enough to decide what to do without
    opening a database.

    Also lists rows PARKED after three consecutive content refusals (`parked: true`, review reason
    `repeated_rejection`) — failures that have stopped retrying, so a fix to the check or the glossary
    has a retry button to press (Q85).

    Cursor-paginated, unlike the glossary: a bad deploy or a provider outage can fail tens of thousands
    of rows at once, and this is the screen you would open precisely then.

    Filter with `locale`, `surface` and `reason`. `reason` is a substring match on the stored error, so
    `?reason=byte-identical` isolates the passthrough class — the one a glossary entry fixes — from
    genuine provider errors, which is the first question worth asking about any batch of failures.

    Requires staff + `translations.view`.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        locale (str | Unset):
        surface (str | Unset):
        reason (str | Unset):
        object_ref (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TranslationFailurePage
    """

    return sync_detailed(
        client=client,
        cursor=cursor,
        limit=limit,
        locale=locale,
        surface=surface,
        reason=reason,
        object_ref=object_ref,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    locale: str | Unset = UNSET,
    surface: str | Unset = UNSET,
    reason: str | Unset = UNSET,
    object_ref: str | Unset = UNSET,
) -> Response[Error | TranslationFailurePage]:
    """Every translation that failed, with the reason (staff).

     The drill-down behind the coverage matrix's `failed` count. One row per (string, locale) that
    errored, carrying the **source text** and the **exact error** — enough to decide what to do without
    opening a database.

    Also lists rows PARKED after three consecutive content refusals (`parked: true`, review reason
    `repeated_rejection`) — failures that have stopped retrying, so a fix to the check or the glossary
    has a retry button to press (Q85).

    Cursor-paginated, unlike the glossary: a bad deploy or a provider outage can fail tens of thousands
    of rows at once, and this is the screen you would open precisely then.

    Filter with `locale`, `surface` and `reason`. `reason` is a substring match on the stored error, so
    `?reason=byte-identical` isolates the passthrough class — the one a glossary entry fixes — from
    genuine provider errors, which is the first question worth asking about any batch of failures.

    Requires staff + `translations.view`.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        locale (str | Unset):
        surface (str | Unset):
        reason (str | Unset):
        object_ref (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TranslationFailurePage]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
        locale=locale,
        surface=surface,
        reason=reason,
        object_ref=object_ref,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    locale: str | Unset = UNSET,
    surface: str | Unset = UNSET,
    reason: str | Unset = UNSET,
    object_ref: str | Unset = UNSET,
) -> Error | TranslationFailurePage | None:
    """Every translation that failed, with the reason (staff).

     The drill-down behind the coverage matrix's `failed` count. One row per (string, locale) that
    errored, carrying the **source text** and the **exact error** — enough to decide what to do without
    opening a database.

    Also lists rows PARKED after three consecutive content refusals (`parked: true`, review reason
    `repeated_rejection`) — failures that have stopped retrying, so a fix to the check or the glossary
    has a retry button to press (Q85).

    Cursor-paginated, unlike the glossary: a bad deploy or a provider outage can fail tens of thousands
    of rows at once, and this is the screen you would open precisely then.

    Filter with `locale`, `surface` and `reason`. `reason` is a substring match on the stored error, so
    `?reason=byte-identical` isolates the passthrough class — the one a glossary entry fixes — from
    genuine provider errors, which is the first question worth asking about any batch of failures.

    Requires staff + `translations.view`.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        locale (str | Unset):
        surface (str | Unset):
        reason (str | Unset):
        object_ref (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TranslationFailurePage
    """

    return (
        await asyncio_detailed(
            client=client,
            cursor=cursor,
            limit=limit,
            locale=locale,
            surface=surface,
            reason=reason,
            object_ref=object_ref,
        )
    ).parsed
