from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_provider_account_events_include_retired import ListProviderAccountEventsIncludeRetired
from ...models.list_provider_account_events_kind import ListProviderAccountEventsKind
from ...models.provider_account_event_list import ProviderAccountEventList
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    category: str | Unset = UNSET,
    kind: ListProviderAccountEventsKind | Unset = UNSET,
    include_retired: ListProviderAccountEventsIncludeRetired | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["category"] = category

    json_kind: str | Unset = UNSET
    if not isinstance(kind, Unset):
        json_kind = kind.value

    params["kind"] = json_kind

    json_include_retired: str | Unset = UNSET
    if not isinstance(include_retired, Unset):
        json_include_retired = include_retired.value

    params["include_retired"] = json_include_retired

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/provider-accounts/events",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ProviderAccountEventList | None:
    if response.status_code == 200:
        response_200 = ProviderAccountEventList.from_dict(response.json())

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
) -> Response[Error | ProviderAccountEventList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    category: str | Unset = UNSET,
    kind: ListProviderAccountEventsKind | Unset = UNSET,
    include_retired: ListProviderAccountEventsIncludeRetired | Unset = UNSET,
) -> Response[Error | ProviderAccountEventList]:
    """The provider-account health feed (staff).

     Append-only record of account health **transitions** — recovered, failed, a capability that was
    proved and is now gone, and a pool that has run empty. Transitions only: a dead account is announced
    once, not on every sweep. Requires staff + `platform.provider_accounts.manage`.

    Args:
        category (str | Unset):
        kind (ListProviderAccountEventsKind | Unset):
        include_retired (ListProviderAccountEventsIncludeRetired | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ProviderAccountEventList]
    """

    kwargs = _get_kwargs(
        category=category,
        kind=kind,
        include_retired=include_retired,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    category: str | Unset = UNSET,
    kind: ListProviderAccountEventsKind | Unset = UNSET,
    include_retired: ListProviderAccountEventsIncludeRetired | Unset = UNSET,
) -> Error | ProviderAccountEventList | None:
    """The provider-account health feed (staff).

     Append-only record of account health **transitions** — recovered, failed, a capability that was
    proved and is now gone, and a pool that has run empty. Transitions only: a dead account is announced
    once, not on every sweep. Requires staff + `platform.provider_accounts.manage`.

    Args:
        category (str | Unset):
        kind (ListProviderAccountEventsKind | Unset):
        include_retired (ListProviderAccountEventsIncludeRetired | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ProviderAccountEventList
    """

    return sync_detailed(
        client=client,
        category=category,
        kind=kind,
        include_retired=include_retired,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    category: str | Unset = UNSET,
    kind: ListProviderAccountEventsKind | Unset = UNSET,
    include_retired: ListProviderAccountEventsIncludeRetired | Unset = UNSET,
) -> Response[Error | ProviderAccountEventList]:
    """The provider-account health feed (staff).

     Append-only record of account health **transitions** — recovered, failed, a capability that was
    proved and is now gone, and a pool that has run empty. Transitions only: a dead account is announced
    once, not on every sweep. Requires staff + `platform.provider_accounts.manage`.

    Args:
        category (str | Unset):
        kind (ListProviderAccountEventsKind | Unset):
        include_retired (ListProviderAccountEventsIncludeRetired | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ProviderAccountEventList]
    """

    kwargs = _get_kwargs(
        category=category,
        kind=kind,
        include_retired=include_retired,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    category: str | Unset = UNSET,
    kind: ListProviderAccountEventsKind | Unset = UNSET,
    include_retired: ListProviderAccountEventsIncludeRetired | Unset = UNSET,
) -> Error | ProviderAccountEventList | None:
    """The provider-account health feed (staff).

     Append-only record of account health **transitions** — recovered, failed, a capability that was
    proved and is now gone, and a pool that has run empty. Transitions only: a dead account is announced
    once, not on every sweep. Requires staff + `platform.provider_accounts.manage`.

    Args:
        category (str | Unset):
        kind (ListProviderAccountEventsKind | Unset):
        include_retired (ListProviderAccountEventsIncludeRetired | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ProviderAccountEventList
    """

    return (
        await asyncio_detailed(
            client=client,
            category=category,
            kind=kind,
            include_retired=include_retired,
        )
    ).parsed
