from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.connect_refusal import ConnectRefusal
from ...models.error import Error
from ...models.redeem_connect_panel_line_body import RedeemConnectPanelLineBody
from ...models.redeem_connect_panel_line_response_200 import RedeemConnectPanelLineResponse200
from ...types import Response


def _get_kwargs(
    *,
    body: RedeemConnectPanelLineBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/connect/panel",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ConnectRefusal | Error | RedeemConnectPanelLineResponse200 | None:
    if response.status_code == 200:
        response_200 = RedeemConnectPanelLineResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = ConnectRefusal.from_dict(response.json())

        return response_400

    if response.status_code == 401:
        response_401 = ConnectRefusal.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = ConnectRefusal.from_dict(response.json())

        return response_403

    if response.status_code == 409:
        response_409 = ConnectRefusal.from_dict(response.json())

        return response_409

    if response.status_code == 410:
        response_410 = ConnectRefusal.from_dict(response.json())

        return response_410

    if response.status_code == 422:
        response_422 = ConnectRefusal.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if response.status_code == 503:
        response_503 = ConnectRefusal.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ConnectRefusal | Error | RedeemConnectPanelLineResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: RedeemConnectPanelLineBody,
) -> Response[ConnectRefusal | Error | RedeemConnectPanelLineResponse200]:
    """Spend a single-use panel line and issue this server's own login (machine-to-engine).

     Called once by the panel script. The private key and the pinned host key are stored in Vault and
    never returned; only the public key is. On a cPanel/Plesk machine no panel build is started
    (`panel_state` `move_access`). The address signed in to later is the address of this request, never
    a stated one. Every refusal leaves the line unspent. Refusal codes: `unknown_token` 401, `wrong_org`
    403, `token_used`, `panel_already_installed`, `panel_login_exists` 409, `token_expired` 410,
    `panel_not_connected`, `panel_os_unsupported`, `panel_host_key_invalid`, `panel_address_unusable`,
    `not_in_good_standing` 422, `panel_access_unavailable` 503. Throttled `connect-agent` 60/min.

    Args:
        body (RedeemConnectPanelLineBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ConnectRefusal | Error | RedeemConnectPanelLineResponse200]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: RedeemConnectPanelLineBody,
) -> ConnectRefusal | Error | RedeemConnectPanelLineResponse200 | None:
    """Spend a single-use panel line and issue this server's own login (machine-to-engine).

     Called once by the panel script. The private key and the pinned host key are stored in Vault and
    never returned; only the public key is. On a cPanel/Plesk machine no panel build is started
    (`panel_state` `move_access`). The address signed in to later is the address of this request, never
    a stated one. Every refusal leaves the line unspent. Refusal codes: `unknown_token` 401, `wrong_org`
    403, `token_used`, `panel_already_installed`, `panel_login_exists` 409, `token_expired` 410,
    `panel_not_connected`, `panel_os_unsupported`, `panel_host_key_invalid`, `panel_address_unusable`,
    `not_in_good_standing` 422, `panel_access_unavailable` 503. Throttled `connect-agent` 60/min.

    Args:
        body (RedeemConnectPanelLineBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ConnectRefusal | Error | RedeemConnectPanelLineResponse200
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: RedeemConnectPanelLineBody,
) -> Response[ConnectRefusal | Error | RedeemConnectPanelLineResponse200]:
    """Spend a single-use panel line and issue this server's own login (machine-to-engine).

     Called once by the panel script. The private key and the pinned host key are stored in Vault and
    never returned; only the public key is. On a cPanel/Plesk machine no panel build is started
    (`panel_state` `move_access`). The address signed in to later is the address of this request, never
    a stated one. Every refusal leaves the line unspent. Refusal codes: `unknown_token` 401, `wrong_org`
    403, `token_used`, `panel_already_installed`, `panel_login_exists` 409, `token_expired` 410,
    `panel_not_connected`, `panel_os_unsupported`, `panel_host_key_invalid`, `panel_address_unusable`,
    `not_in_good_standing` 422, `panel_access_unavailable` 503. Throttled `connect-agent` 60/min.

    Args:
        body (RedeemConnectPanelLineBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ConnectRefusal | Error | RedeemConnectPanelLineResponse200]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: RedeemConnectPanelLineBody,
) -> ConnectRefusal | Error | RedeemConnectPanelLineResponse200 | None:
    """Spend a single-use panel line and issue this server's own login (machine-to-engine).

     Called once by the panel script. The private key and the pinned host key are stored in Vault and
    never returned; only the public key is. On a cPanel/Plesk machine no panel build is started
    (`panel_state` `move_access`). The address signed in to later is the address of this request, never
    a stated one. Every refusal leaves the line unspent. Refusal codes: `unknown_token` 401, `wrong_org`
    403, `token_used`, `panel_already_installed`, `panel_login_exists` 409, `token_expired` 410,
    `panel_not_connected`, `panel_os_unsupported`, `panel_host_key_invalid`, `panel_address_unusable`,
    `not_in_good_standing` 422, `panel_access_unavailable` 503. Throttled `connect-agent` 60/min.

    Args:
        body (RedeemConnectPanelLineBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ConnectRefusal | Error | RedeemConnectPanelLineResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
