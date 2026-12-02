from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_flood_action_page import AdminFloodActionPage
from ...models.error import Error
from ...models.list_admin_flood_actions_state import ListAdminFloodActionsState
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    state: ListAdminFloodActionsState | Unset = UNSET,
    limit: int | Unset = 50,
    offset: int | Unset = 0,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_state: str | Unset = UNSET
    if not isinstance(state, Unset):
        json_state = state.value

    params["state"] = json_state

    params["limit"] = limit

    params["offset"] = offset

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/security/flood-actions",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminFloodActionPage | Error | None:
    if response.status_code == 200:
        response_200 = AdminFloodActionPage.from_dict(response.json())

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
) -> Response[AdminFloodActionPage | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    state: ListAdminFloodActionsState | Unset = UNSET,
    limit: int | Unset = 50,
    offset: int | Unset = 0,
) -> Response[AdminFloodActionPage | Error]:
    """Every automatic flood protection, newest first (staff).

     s1014 L04 (docs/946 §G2). One row per protection the flood guard applied: why (`trigger` `sustained`
    · `danger` · `box_saturated`), the box, peak and last rate, the hold (restarted by every loud pass,
    `loud_at`), whether the origin check and Cloudflare Under Attack are on, the last edge read-back and
    its error, and how often Under Attack was found switched off (`ua_off_seen`). `state=active|lifted`
    filters; paged by `limit` (≤ 200) and `offset`, `total` counts all. Requires staff + `sites.view`.

    Args:
        state (ListAdminFloodActionsState | Unset):
        limit (int | Unset):  Default: 50.
        offset (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminFloodActionPage | Error]
    """

    kwargs = _get_kwargs(
        state=state,
        limit=limit,
        offset=offset,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    state: ListAdminFloodActionsState | Unset = UNSET,
    limit: int | Unset = 50,
    offset: int | Unset = 0,
) -> AdminFloodActionPage | Error | None:
    """Every automatic flood protection, newest first (staff).

     s1014 L04 (docs/946 §G2). One row per protection the flood guard applied: why (`trigger` `sustained`
    · `danger` · `box_saturated`), the box, peak and last rate, the hold (restarted by every loud pass,
    `loud_at`), whether the origin check and Cloudflare Under Attack are on, the last edge read-back and
    its error, and how often Under Attack was found switched off (`ua_off_seen`). `state=active|lifted`
    filters; paged by `limit` (≤ 200) and `offset`, `total` counts all. Requires staff + `sites.view`.

    Args:
        state (ListAdminFloodActionsState | Unset):
        limit (int | Unset):  Default: 50.
        offset (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminFloodActionPage | Error
    """

    return sync_detailed(
        client=client,
        state=state,
        limit=limit,
        offset=offset,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    state: ListAdminFloodActionsState | Unset = UNSET,
    limit: int | Unset = 50,
    offset: int | Unset = 0,
) -> Response[AdminFloodActionPage | Error]:
    """Every automatic flood protection, newest first (staff).

     s1014 L04 (docs/946 §G2). One row per protection the flood guard applied: why (`trigger` `sustained`
    · `danger` · `box_saturated`), the box, peak and last rate, the hold (restarted by every loud pass,
    `loud_at`), whether the origin check and Cloudflare Under Attack are on, the last edge read-back and
    its error, and how often Under Attack was found switched off (`ua_off_seen`). `state=active|lifted`
    filters; paged by `limit` (≤ 200) and `offset`, `total` counts all. Requires staff + `sites.view`.

    Args:
        state (ListAdminFloodActionsState | Unset):
        limit (int | Unset):  Default: 50.
        offset (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminFloodActionPage | Error]
    """

    kwargs = _get_kwargs(
        state=state,
        limit=limit,
        offset=offset,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    state: ListAdminFloodActionsState | Unset = UNSET,
    limit: int | Unset = 50,
    offset: int | Unset = 0,
) -> AdminFloodActionPage | Error | None:
    """Every automatic flood protection, newest first (staff).

     s1014 L04 (docs/946 §G2). One row per protection the flood guard applied: why (`trigger` `sustained`
    · `danger` · `box_saturated`), the box, peak and last rate, the hold (restarted by every loud pass,
    `loud_at`), whether the origin check and Cloudflare Under Attack are on, the last edge read-back and
    its error, and how often Under Attack was found switched off (`ua_off_seen`). `state=active|lifted`
    filters; paged by `limit` (≤ 200) and `offset`, `total` counts all. Requires staff + `sites.view`.

    Args:
        state (ListAdminFloodActionsState | Unset):
        limit (int | Unset):  Default: 50.
        offset (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminFloodActionPage | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            state=state,
            limit=limit,
            offset=offset,
        )
    ).parsed
