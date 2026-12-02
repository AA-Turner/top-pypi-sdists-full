from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/public/staff-app/zinn-live-chat-setup.exe",
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | None:
    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error]:
    """The Windows desktop app's installer, newest build — a stable link.

     **Anonymous**, by design, like the APK: the app holds no credential and opens the admin's own sign-
    in. `404` until a Windows build is published (`manage.py publish_staff_app --platform windows`).
    While no code-signing certificate exists the installer is unsigned (`signed_by` empty on
    `getAdminStaffApp`).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | None:
    """The Windows desktop app's installer, newest build — a stable link.

     **Anonymous**, by design, like the APK: the app holds no credential and opens the admin's own sign-
    in. `404` until a Windows build is published (`manage.py publish_staff_app --platform windows`).
    While no code-signing certificate exists the installer is unsigned (`signed_by` empty on
    `getAdminStaffApp`).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error]:
    """The Windows desktop app's installer, newest build — a stable link.

     **Anonymous**, by design, like the APK: the app holds no credential and opens the admin's own sign-
    in. `404` until a Windows build is published (`manage.py publish_staff_app --platform windows`).
    While no code-signing certificate exists the installer is unsigned (`signed_by` empty on
    `getAdminStaffApp`).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | None:
    """The Windows desktop app's installer, newest build — a stable link.

     **Anonymous**, by design, like the APK: the app holds no credential and opens the admin's own sign-
    in. `404` until a Windows build is published (`manage.py publish_staff_app --platform windows`).
    While no code-signing certificate exists the installer is unsigned (`signed_by` empty on
    `getAdminStaffApp`).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
