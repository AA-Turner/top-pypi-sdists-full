from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_admin_staff_app_response_200 import GetAdminStaffAppResponse200
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/live-chat/app",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GetAdminStaffAppResponse200 | None:
    if response.status_code == 200:
        response_200 = GetAdminStaffAppResponse200.from_dict(response.json())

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
) -> Response[Error | GetAdminStaffAppResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | GetAdminStaffAppResponse200]:
    """The staff phone app build admin offers for download.

     Staff only (`tickets.view`). "Zinn® Live Chat" — the admin's live-chat screen as an Android app (a
    Trusted Web Activity) with its Web Push notifications, downloadable like V1's staff app. `app` is
    `null` until a build is published (`manage.py publish_staff_app`).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetAdminStaffAppResponse200]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | GetAdminStaffAppResponse200 | None:
    """The staff phone app build admin offers for download.

     Staff only (`tickets.view`). "Zinn® Live Chat" — the admin's live-chat screen as an Android app (a
    Trusted Web Activity) with its Web Push notifications, downloadable like V1's staff app. `app` is
    `null` until a build is published (`manage.py publish_staff_app`).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetAdminStaffAppResponse200
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | GetAdminStaffAppResponse200]:
    """The staff phone app build admin offers for download.

     Staff only (`tickets.view`). "Zinn® Live Chat" — the admin's live-chat screen as an Android app (a
    Trusted Web Activity) with its Web Push notifications, downloadable like V1's staff app. `app` is
    `null` until a build is published (`manage.py publish_staff_app`).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetAdminStaffAppResponse200]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | GetAdminStaffAppResponse200 | None:
    """The staff phone app build admin offers for download.

     Staff only (`tickets.view`). "Zinn® Live Chat" — the admin's live-chat screen as an Android app (a
    Trusted Web Activity) with its Web Push notifications, downloadable like V1's staff app. `app` is
    `null` until a build is published (`manage.py publish_staff_app`).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetAdminStaffAppResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
