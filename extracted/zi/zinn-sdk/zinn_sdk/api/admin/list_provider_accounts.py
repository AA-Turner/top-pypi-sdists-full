from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_provider_accounts_enabled import ListProviderAccountsEnabled
from ...models.list_provider_accounts_scope import ListProviderAccountsScope
from ...models.list_provider_accounts_status import ListProviderAccountsStatus
from ...models.provider_account_list import ProviderAccountList
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    category: str | Unset = UNSET,
    scope: ListProviderAccountsScope | Unset = UNSET,
    status: ListProviderAccountsStatus | Unset = UNSET,
    vendor: str | Unset = UNSET,
    enabled: ListProviderAccountsEnabled | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["cursor"] = cursor

    params["limit"] = limit

    params["category"] = category

    json_scope: str | Unset = UNSET
    if not isinstance(scope, Unset):
        json_scope = scope.value

    params["scope"] = json_scope

    json_status: str | Unset = UNSET
    if not isinstance(status, Unset):
        json_status = status.value

    params["status"] = json_status

    params["vendor"] = vendor

    json_enabled: str | Unset = UNSET
    if not isinstance(enabled, Unset):
        json_enabled = enabled.value

    params["enabled"] = json_enabled

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/provider-accounts",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ProviderAccountList | None:
    if response.status_code == 200:
        response_200 = ProviderAccountList.from_dict(response.json())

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
) -> Response[Error | ProviderAccountList]:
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
    category: str | Unset = UNSET,
    scope: ListProviderAccountsScope | Unset = UNSET,
    status: ListProviderAccountsStatus | Unset = UNSET,
    vendor: str | Unset = UNSET,
    enabled: ListProviderAccountsEnabled | Unset = UNSET,
) -> Response[Error | ProviderAccountList]:
    """The provider account pools with per-account health (staff).

     Every CDN / DNS / registrar / hosting provider account the platform holds, in `platform` scope (the
    platform's own pool) and `org` scope (a customer's own BYO account), with what the last probe
    **proved** (`capabilities`), what it could not confirm (`unverified`), and how many sites are placed
    on it. Never a credential — only the Vault pointer. `summary` is present on the **first page only**
    and is an aggregate over the whole pool, so KPI tiles must read it there rather than counting the
    loaded rows. Requires staff + `platform.provider_accounts.manage`.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        category (str | Unset):
        scope (ListProviderAccountsScope | Unset):
        status (ListProviderAccountsStatus | Unset):
        vendor (str | Unset):
        enabled (ListProviderAccountsEnabled | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ProviderAccountList]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
        category=category,
        scope=scope,
        status=status,
        vendor=vendor,
        enabled=enabled,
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
    category: str | Unset = UNSET,
    scope: ListProviderAccountsScope | Unset = UNSET,
    status: ListProviderAccountsStatus | Unset = UNSET,
    vendor: str | Unset = UNSET,
    enabled: ListProviderAccountsEnabled | Unset = UNSET,
) -> Error | ProviderAccountList | None:
    """The provider account pools with per-account health (staff).

     Every CDN / DNS / registrar / hosting provider account the platform holds, in `platform` scope (the
    platform's own pool) and `org` scope (a customer's own BYO account), with what the last probe
    **proved** (`capabilities`), what it could not confirm (`unverified`), and how many sites are placed
    on it. Never a credential — only the Vault pointer. `summary` is present on the **first page only**
    and is an aggregate over the whole pool, so KPI tiles must read it there rather than counting the
    loaded rows. Requires staff + `platform.provider_accounts.manage`.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        category (str | Unset):
        scope (ListProviderAccountsScope | Unset):
        status (ListProviderAccountsStatus | Unset):
        vendor (str | Unset):
        enabled (ListProviderAccountsEnabled | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ProviderAccountList
    """

    return sync_detailed(
        client=client,
        cursor=cursor,
        limit=limit,
        category=category,
        scope=scope,
        status=status,
        vendor=vendor,
        enabled=enabled,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    category: str | Unset = UNSET,
    scope: ListProviderAccountsScope | Unset = UNSET,
    status: ListProviderAccountsStatus | Unset = UNSET,
    vendor: str | Unset = UNSET,
    enabled: ListProviderAccountsEnabled | Unset = UNSET,
) -> Response[Error | ProviderAccountList]:
    """The provider account pools with per-account health (staff).

     Every CDN / DNS / registrar / hosting provider account the platform holds, in `platform` scope (the
    platform's own pool) and `org` scope (a customer's own BYO account), with what the last probe
    **proved** (`capabilities`), what it could not confirm (`unverified`), and how many sites are placed
    on it. Never a credential — only the Vault pointer. `summary` is present on the **first page only**
    and is an aggregate over the whole pool, so KPI tiles must read it there rather than counting the
    loaded rows. Requires staff + `platform.provider_accounts.manage`.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        category (str | Unset):
        scope (ListProviderAccountsScope | Unset):
        status (ListProviderAccountsStatus | Unset):
        vendor (str | Unset):
        enabled (ListProviderAccountsEnabled | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ProviderAccountList]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
        category=category,
        scope=scope,
        status=status,
        vendor=vendor,
        enabled=enabled,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    category: str | Unset = UNSET,
    scope: ListProviderAccountsScope | Unset = UNSET,
    status: ListProviderAccountsStatus | Unset = UNSET,
    vendor: str | Unset = UNSET,
    enabled: ListProviderAccountsEnabled | Unset = UNSET,
) -> Error | ProviderAccountList | None:
    """The provider account pools with per-account health (staff).

     Every CDN / DNS / registrar / hosting provider account the platform holds, in `platform` scope (the
    platform's own pool) and `org` scope (a customer's own BYO account), with what the last probe
    **proved** (`capabilities`), what it could not confirm (`unverified`), and how many sites are placed
    on it. Never a credential — only the Vault pointer. `summary` is present on the **first page only**
    and is an aggregate over the whole pool, so KPI tiles must read it there rather than counting the
    loaded rows. Requires staff + `platform.provider_accounts.manage`.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        category (str | Unset):
        scope (ListProviderAccountsScope | Unset):
        status (ListProviderAccountsStatus | Unset):
        vendor (str | Unset):
        enabled (ListProviderAccountsEnabled | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ProviderAccountList
    """

    return (
        await asyncio_detailed(
            client=client,
            cursor=cursor,
            limit=limit,
            category=category,
            scope=scope,
            status=status,
            vendor=vendor,
            enabled=enabled,
        )
    ).parsed
