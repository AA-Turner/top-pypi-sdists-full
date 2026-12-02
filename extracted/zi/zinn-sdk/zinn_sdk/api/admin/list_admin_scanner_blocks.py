from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_scanner_block_page import AdminScannerBlockPage
from ...models.error import Error
from ...models.list_admin_scanner_blocks_state import ListAdminScannerBlocksState
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    state: ListAdminScannerBlocksState | Unset = UNSET,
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
        "url": "/v1/admin/security/scanner-blocks",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminScannerBlockPage | Error | None:
    if response.status_code == 200:
        response_200 = AdminScannerBlockPage.from_dict(response.json())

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
) -> Response[AdminScannerBlockPage | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    state: ListAdminScannerBlocksState | Unset = UNSET,
    limit: int | Unset = 50,
    offset: int | Unset = 0,
) -> Response[AdminScannerBlockPage | Error]:
    """Scanner auto-blocks — what is (or, while enforcement is off, would be) blocked (staff).

     s1014 L04 (V1 92be100ff). An address that asks our sites for at least 15 DISTINCT scanner-probe
    paths (`.env`, `.git/`, `phpinfo`, credential files …) in 10 minutes on one box, or 10 on two boxes
    at once, is blocked for 24 h, then 3 d, 7 d, 30 d on repeats within 30 days. Never a Cloudflare
    edge, a private range, or one of our own boxes. While the switch's `enforce` is off every block is
    recorded only (`enforced: false`) and `would_block_not_enforced` counts them. `state=active`
    filters; paged by `limit` (≤ 200) and `offset`. Requires staff + `sites.view`.

    Args:
        state (ListAdminScannerBlocksState | Unset):
        limit (int | Unset):  Default: 50.
        offset (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminScannerBlockPage | Error]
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
    state: ListAdminScannerBlocksState | Unset = UNSET,
    limit: int | Unset = 50,
    offset: int | Unset = 0,
) -> AdminScannerBlockPage | Error | None:
    """Scanner auto-blocks — what is (or, while enforcement is off, would be) blocked (staff).

     s1014 L04 (V1 92be100ff). An address that asks our sites for at least 15 DISTINCT scanner-probe
    paths (`.env`, `.git/`, `phpinfo`, credential files …) in 10 minutes on one box, or 10 on two boxes
    at once, is blocked for 24 h, then 3 d, 7 d, 30 d on repeats within 30 days. Never a Cloudflare
    edge, a private range, or one of our own boxes. While the switch's `enforce` is off every block is
    recorded only (`enforced: false`) and `would_block_not_enforced` counts them. `state=active`
    filters; paged by `limit` (≤ 200) and `offset`. Requires staff + `sites.view`.

    Args:
        state (ListAdminScannerBlocksState | Unset):
        limit (int | Unset):  Default: 50.
        offset (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminScannerBlockPage | Error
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
    state: ListAdminScannerBlocksState | Unset = UNSET,
    limit: int | Unset = 50,
    offset: int | Unset = 0,
) -> Response[AdminScannerBlockPage | Error]:
    """Scanner auto-blocks — what is (or, while enforcement is off, would be) blocked (staff).

     s1014 L04 (V1 92be100ff). An address that asks our sites for at least 15 DISTINCT scanner-probe
    paths (`.env`, `.git/`, `phpinfo`, credential files …) in 10 minutes on one box, or 10 on two boxes
    at once, is blocked for 24 h, then 3 d, 7 d, 30 d on repeats within 30 days. Never a Cloudflare
    edge, a private range, or one of our own boxes. While the switch's `enforce` is off every block is
    recorded only (`enforced: false`) and `would_block_not_enforced` counts them. `state=active`
    filters; paged by `limit` (≤ 200) and `offset`. Requires staff + `sites.view`.

    Args:
        state (ListAdminScannerBlocksState | Unset):
        limit (int | Unset):  Default: 50.
        offset (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminScannerBlockPage | Error]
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
    state: ListAdminScannerBlocksState | Unset = UNSET,
    limit: int | Unset = 50,
    offset: int | Unset = 0,
) -> AdminScannerBlockPage | Error | None:
    """Scanner auto-blocks — what is (or, while enforcement is off, would be) blocked (staff).

     s1014 L04 (V1 92be100ff). An address that asks our sites for at least 15 DISTINCT scanner-probe
    paths (`.env`, `.git/`, `phpinfo`, credential files …) in 10 minutes on one box, or 10 on two boxes
    at once, is blocked for 24 h, then 3 d, 7 d, 30 d on repeats within 30 days. Never a Cloudflare
    edge, a private range, or one of our own boxes. While the switch's `enforce` is off every block is
    recorded only (`enforced: false`) and `would_block_not_enforced` counts them. `state=active`
    filters; paged by `limit` (≤ 200) and `offset`. Requires staff + `sites.view`.

    Args:
        state (ListAdminScannerBlocksState | Unset):
        limit (int | Unset):  Default: 50.
        offset (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminScannerBlockPage | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            state=state,
            limit=limit,
            offset=offset,
        )
    ).parsed
