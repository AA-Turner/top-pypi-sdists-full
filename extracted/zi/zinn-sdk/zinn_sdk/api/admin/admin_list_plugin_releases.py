from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_list_plugin_releases_kind import AdminListPluginReleasesKind
from ...models.admin_plugin_release_list import AdminPluginReleaseList
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    kind: AdminListPluginReleasesKind | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_kind: str | Unset = UNSET
    if not isinstance(kind, Unset):
        json_kind = kind.value

    params["kind"] = json_kind

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/plugins/releases",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminPluginReleaseList | Error | None:
    if response.status_code == 200:
        response_200 = AdminPluginReleaseList.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AdminPluginReleaseList | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    kind: AdminListPluginReleasesKind | Unset = UNSET,
) -> Response[AdminPluginReleaseList | Error]:
    """Every published plugin release (staff).

     Requires staff `wpplugins.publish`.

    Covers both the WordPress plugins and the billing-panel provisioning modules, and the console reads
    it from two screens — `WordPress plugins` and `Reseller integrations` — each passing its own `kind`.
    An unrecognised `kind` returns an empty list rather than everything, exactly as the public catalogue
    does: a screen offering resellers a WHMCS module must never silently render the WordPress plugins
    instead.

    Args:
        kind (AdminListPluginReleasesKind | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminPluginReleaseList | Error]
    """

    kwargs = _get_kwargs(
        kind=kind,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    kind: AdminListPluginReleasesKind | Unset = UNSET,
) -> AdminPluginReleaseList | Error | None:
    """Every published plugin release (staff).

     Requires staff `wpplugins.publish`.

    Covers both the WordPress plugins and the billing-panel provisioning modules, and the console reads
    it from two screens — `WordPress plugins` and `Reseller integrations` — each passing its own `kind`.
    An unrecognised `kind` returns an empty list rather than everything, exactly as the public catalogue
    does: a screen offering resellers a WHMCS module must never silently render the WordPress plugins
    instead.

    Args:
        kind (AdminListPluginReleasesKind | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminPluginReleaseList | Error
    """

    return sync_detailed(
        client=client,
        kind=kind,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    kind: AdminListPluginReleasesKind | Unset = UNSET,
) -> Response[AdminPluginReleaseList | Error]:
    """Every published plugin release (staff).

     Requires staff `wpplugins.publish`.

    Covers both the WordPress plugins and the billing-panel provisioning modules, and the console reads
    it from two screens — `WordPress plugins` and `Reseller integrations` — each passing its own `kind`.
    An unrecognised `kind` returns an empty list rather than everything, exactly as the public catalogue
    does: a screen offering resellers a WHMCS module must never silently render the WordPress plugins
    instead.

    Args:
        kind (AdminListPluginReleasesKind | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminPluginReleaseList | Error]
    """

    kwargs = _get_kwargs(
        kind=kind,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    kind: AdminListPluginReleasesKind | Unset = UNSET,
) -> AdminPluginReleaseList | Error | None:
    """Every published plugin release (staff).

     Requires staff `wpplugins.publish`.

    Covers both the WordPress plugins and the billing-panel provisioning modules, and the console reads
    it from two screens — `WordPress plugins` and `Reseller integrations` — each passing its own `kind`.
    An unrecognised `kind` returns an empty list rather than everything, exactly as the public catalogue
    does: a screen offering resellers a WHMCS module must never silently render the WordPress plugins
    instead.

    Args:
        kind (AdminListPluginReleasesKind | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminPluginReleaseList | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            kind=kind,
        )
    ).parsed
