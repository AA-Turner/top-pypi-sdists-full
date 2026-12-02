from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_owner_notice_settings_update import AdminOwnerNoticeSettingsUpdate
from ...models.error import Error
from ...models.update_admin_owner_notices_response_200 import UpdateAdminOwnerNoticesResponse200
from ...types import Response


def _get_kwargs(
    *,
    body: AdminOwnerNoticeSettingsUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/admin/owner-notices",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | UpdateAdminOwnerNoticesResponse200 | None:
    if response.status_code == 200:
        response_200 = UpdateAdminOwnerNoticesResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())

        return response_400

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
) -> Response[Error | UpdateAdminOwnerNoticesResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AdminOwnerNoticeSettingsUpdate,
) -> Response[Error | UpdateAdminOwnerNoticesResponse200]:
    """Switch an owner notice on or off, or choose its channels.

     Audit-logged with the before and after values. Live notices go to Telegram unless a channel list is
    set. Requires staff + `plans.edit`.

    Args:
        body (AdminOwnerNoticeSettingsUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | UpdateAdminOwnerNoticesResponse200]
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
    body: AdminOwnerNoticeSettingsUpdate,
) -> Error | UpdateAdminOwnerNoticesResponse200 | None:
    """Switch an owner notice on or off, or choose its channels.

     Audit-logged with the before and after values. Live notices go to Telegram unless a channel list is
    set. Requires staff + `plans.edit`.

    Args:
        body (AdminOwnerNoticeSettingsUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | UpdateAdminOwnerNoticesResponse200
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AdminOwnerNoticeSettingsUpdate,
) -> Response[Error | UpdateAdminOwnerNoticesResponse200]:
    """Switch an owner notice on or off, or choose its channels.

     Audit-logged with the before and after values. Live notices go to Telegram unless a channel list is
    set. Requires staff + `plans.edit`.

    Args:
        body (AdminOwnerNoticeSettingsUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | UpdateAdminOwnerNoticesResponse200]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: AdminOwnerNoticeSettingsUpdate,
) -> Error | UpdateAdminOwnerNoticesResponse200 | None:
    """Switch an owner notice on or off, or choose its channels.

     Audit-logged with the before and after values. Live notices go to Telegram unless a channel list is
    set. Requires staff + `plans.edit`.

    Args:
        body (AdminOwnerNoticeSettingsUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | UpdateAdminOwnerNoticesResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
