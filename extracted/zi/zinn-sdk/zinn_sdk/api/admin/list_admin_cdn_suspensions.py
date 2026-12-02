from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_cdn_suspension_page import AdminCdnSuspensionPage
from ...models.error import Error
from ...models.list_admin_cdn_suspensions_state import ListAdminCdnSuspensionsState
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    state: ListAdminCdnSuspensionsState | Unset = UNSET,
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
        "url": "/v1/admin/cdn/suspensions",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminCdnSuspensionPage | Error | None:
    if response.status_code == 200:
        response_200 = AdminCdnSuspensionPage.from_dict(response.json())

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
) -> Response[AdminCdnSuspensionPage | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    state: ListAdminCdnSuspensionsState | Unset = UNSET,
    limit: int | Unset = 50,
    offset: int | Unset = 0,
) -> Response[AdminCdnSuspensionPage | Error]:
    """Every CDN provider-suspension episode and its automatic move (staff).

     s1014 L04 (docs/946 §G6). One row per episode in which a CDN provider suspended or switched off the
    zone a live site is served from: the provider's raw signal, when it was first and last seen, and the
    automatic move (`automove_status` `waiting` · `moving` · `moved` · `failed` · `not_eligible`, with a
    machine `automove_reason`), the target vendor, and when the customer was told. `state=open|cleared`
    filters; paged by `limit` (≤ 200) and `offset`. Requires staff + `sites.view`.

    Args:
        state (ListAdminCdnSuspensionsState | Unset):
        limit (int | Unset):  Default: 50.
        offset (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminCdnSuspensionPage | Error]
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
    state: ListAdminCdnSuspensionsState | Unset = UNSET,
    limit: int | Unset = 50,
    offset: int | Unset = 0,
) -> AdminCdnSuspensionPage | Error | None:
    """Every CDN provider-suspension episode and its automatic move (staff).

     s1014 L04 (docs/946 §G6). One row per episode in which a CDN provider suspended or switched off the
    zone a live site is served from: the provider's raw signal, when it was first and last seen, and the
    automatic move (`automove_status` `waiting` · `moving` · `moved` · `failed` · `not_eligible`, with a
    machine `automove_reason`), the target vendor, and when the customer was told. `state=open|cleared`
    filters; paged by `limit` (≤ 200) and `offset`. Requires staff + `sites.view`.

    Args:
        state (ListAdminCdnSuspensionsState | Unset):
        limit (int | Unset):  Default: 50.
        offset (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminCdnSuspensionPage | Error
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
    state: ListAdminCdnSuspensionsState | Unset = UNSET,
    limit: int | Unset = 50,
    offset: int | Unset = 0,
) -> Response[AdminCdnSuspensionPage | Error]:
    """Every CDN provider-suspension episode and its automatic move (staff).

     s1014 L04 (docs/946 §G6). One row per episode in which a CDN provider suspended or switched off the
    zone a live site is served from: the provider's raw signal, when it was first and last seen, and the
    automatic move (`automove_status` `waiting` · `moving` · `moved` · `failed` · `not_eligible`, with a
    machine `automove_reason`), the target vendor, and when the customer was told. `state=open|cleared`
    filters; paged by `limit` (≤ 200) and `offset`. Requires staff + `sites.view`.

    Args:
        state (ListAdminCdnSuspensionsState | Unset):
        limit (int | Unset):  Default: 50.
        offset (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminCdnSuspensionPage | Error]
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
    state: ListAdminCdnSuspensionsState | Unset = UNSET,
    limit: int | Unset = 50,
    offset: int | Unset = 0,
) -> AdminCdnSuspensionPage | Error | None:
    """Every CDN provider-suspension episode and its automatic move (staff).

     s1014 L04 (docs/946 §G6). One row per episode in which a CDN provider suspended or switched off the
    zone a live site is served from: the provider's raw signal, when it was first and last seen, and the
    automatic move (`automove_status` `waiting` · `moving` · `moved` · `failed` · `not_eligible`, with a
    machine `automove_reason`), the target vendor, and when the customer was told. `state=open|cleared`
    filters; paged by `limit` (≤ 200) and `offset`. Requires staff + `sites.view`.

    Args:
        state (ListAdminCdnSuspensionsState | Unset):
        limit (int | Unset):  Default: 50.
        offset (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminCdnSuspensionPage | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            state=state,
            limit=limit,
            offset=offset,
        )
    ).parsed
