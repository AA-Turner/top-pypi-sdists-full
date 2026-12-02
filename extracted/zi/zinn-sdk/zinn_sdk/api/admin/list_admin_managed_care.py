from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_admin_managed_care_response_200 import ListAdminManagedCareResponse200
from ...models.list_admin_managed_care_state import ListAdminManagedCareState
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    state: ListAdminManagedCareState | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["cursor"] = cursor

    params["limit"] = limit

    json_state: str | Unset = UNSET
    if not isinstance(state, Unset):
        json_state = state.value

    params["state"] = json_state

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/compute/managed-care",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListAdminManagedCareResponse200 | None:
    if response.status_code == 200:
        response_200 = ListAdminManagedCareResponse200.from_dict(response.json())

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
) -> Response[Error | ListAdminManagedCareResponse200]:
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
    state: ListAdminManagedCareState | Unset = UNSET,
) -> Response[Error | ListAdminManagedCareResponse200]:
    """The managed-care roster — who must be patched, and why.

     SERVERCARE-r2 (docs/1321). Every machine holding the care add-on (`slot=care`), with its mode
    (`zinn_managed` or `zinn_managed_paused`), watch state and the last report. `summary` counts the
    whole estate (not the page): the watch states plus `cared` and `paused`. `?state=` filters by watch
    state; anything else is `422 refusal.compute.unknownCareWatchState`. Requires staff `customer.view`.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        state (ListAdminManagedCareState | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAdminManagedCareResponse200]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
        state=state,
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
    state: ListAdminManagedCareState | Unset = UNSET,
) -> Error | ListAdminManagedCareResponse200 | None:
    """The managed-care roster — who must be patched, and why.

     SERVERCARE-r2 (docs/1321). Every machine holding the care add-on (`slot=care`), with its mode
    (`zinn_managed` or `zinn_managed_paused`), watch state and the last report. `summary` counts the
    whole estate (not the page): the watch states plus `cared` and `paused`. `?state=` filters by watch
    state; anything else is `422 refusal.compute.unknownCareWatchState`. Requires staff `customer.view`.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        state (ListAdminManagedCareState | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAdminManagedCareResponse200
    """

    return sync_detailed(
        client=client,
        cursor=cursor,
        limit=limit,
        state=state,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    state: ListAdminManagedCareState | Unset = UNSET,
) -> Response[Error | ListAdminManagedCareResponse200]:
    """The managed-care roster — who must be patched, and why.

     SERVERCARE-r2 (docs/1321). Every machine holding the care add-on (`slot=care`), with its mode
    (`zinn_managed` or `zinn_managed_paused`), watch state and the last report. `summary` counts the
    whole estate (not the page): the watch states plus `cared` and `paused`. `?state=` filters by watch
    state; anything else is `422 refusal.compute.unknownCareWatchState`. Requires staff `customer.view`.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        state (ListAdminManagedCareState | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAdminManagedCareResponse200]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
        state=state,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    state: ListAdminManagedCareState | Unset = UNSET,
) -> Error | ListAdminManagedCareResponse200 | None:
    """The managed-care roster — who must be patched, and why.

     SERVERCARE-r2 (docs/1321). Every machine holding the care add-on (`slot=care`), with its mode
    (`zinn_managed` or `zinn_managed_paused`), watch state and the last report. `summary` counts the
    whole estate (not the page): the watch states plus `cared` and `paused`. `?state=` filters by watch
    state; anything else is `422 refusal.compute.unknownCareWatchState`. Requires staff `customer.view`.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        state (ListAdminManagedCareState | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAdminManagedCareResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            cursor=cursor,
            limit=limit,
            state=state,
        )
    ).parsed
