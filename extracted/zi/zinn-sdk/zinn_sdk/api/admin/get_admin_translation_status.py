from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_translation_status import AdminTranslationStatus
from ...models.error import Error
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/translations/status",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminTranslationStatus | Error | None:
    if response.status_code == 200:
        response_200 = AdminTranslationStatus.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AdminTranslationStatus | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdminTranslationStatus | Error]:
    """Platform-wide translation coverage + pipeline health (staff).

     Coverage counts per surface and per locale across all tenants, plus pipeline health. Requires staff
    + `translations.view`. The figures are served from a cache that the `zinn-i18n-status-warm` schedule
    refreshes every 15 minutes, so they can be up to ~30 minutes old; `computed_at` says when they were
    built.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminTranslationStatus | Error]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> AdminTranslationStatus | Error | None:
    """Platform-wide translation coverage + pipeline health (staff).

     Coverage counts per surface and per locale across all tenants, plus pipeline health. Requires staff
    + `translations.view`. The figures are served from a cache that the `zinn-i18n-status-warm` schedule
    refreshes every 15 minutes, so they can be up to ~30 minutes old; `computed_at` says when they were
    built.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminTranslationStatus | Error
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdminTranslationStatus | Error]:
    """Platform-wide translation coverage + pipeline health (staff).

     Coverage counts per surface and per locale across all tenants, plus pipeline health. Requires staff
    + `translations.view`. The figures are served from a cache that the `zinn-i18n-status-warm` schedule
    refreshes every 15 minutes, so they can be up to ~30 minutes old; `computed_at` says when they were
    built.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminTranslationStatus | Error]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> AdminTranslationStatus | Error | None:
    """Platform-wide translation coverage + pipeline health (staff).

     Coverage counts per surface and per locale across all tenants, plus pipeline health. Requires staff
    + `translations.view`. The figures are served from a cache that the `zinn-i18n-status-warm` schedule
    refreshes every 15 minutes, so they can be up to ~30 minutes old; `computed_at` says when they were
    built.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminTranslationStatus | Error
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
