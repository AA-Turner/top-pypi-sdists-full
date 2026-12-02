from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_lifecycle_test_send import AdminLifecycleTestSend
from ...models.admin_lifecycle_test_send_request import AdminLifecycleTestSendRequest
from ...models.error import Error
from ...models.send_admin_lifecycle_test_key import SendAdminLifecycleTestKey
from ...types import Response


def _get_kwargs(
    key: SendAdminLifecycleTestKey,
    *,
    body: AdminLifecycleTestSendRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/lifecycle/sequences/{key}/test-send".format(
            key=quote(str(key), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminLifecycleTestSend | Error | None:
    if response.status_code == 201:
        response_201 = AdminLifecycleTestSend.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AdminLifecycleTestSend | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    key: SendAdminLifecycleTestKey,
    *,
    client: AuthenticatedClient | Client,
    body: AdminLifecycleTestSendRequest,
) -> Response[AdminLifecycleTestSend | Error]:
    """Send one step, now, to one of OUR OWN organisations — the proof before switching on.

     Bypasses the switch, the cadence and the frequency cap, so it is REFUSED (422) for any organisation
    that is not internal or test. It goes through the same notification path as a real send (the
    recipient's language, preferences, one-click unsubscribe, delivery rows), and a test send can be
    repeated. Audit-logged (`lifecycle.test_send`). Requires staff + `campaigns.manage`.

    Args:
        key (SendAdminLifecycleTestKey):
        body (AdminLifecycleTestSendRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminLifecycleTestSend | Error]
    """

    kwargs = _get_kwargs(
        key=key,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    key: SendAdminLifecycleTestKey,
    *,
    client: AuthenticatedClient | Client,
    body: AdminLifecycleTestSendRequest,
) -> AdminLifecycleTestSend | Error | None:
    """Send one step, now, to one of OUR OWN organisations — the proof before switching on.

     Bypasses the switch, the cadence and the frequency cap, so it is REFUSED (422) for any organisation
    that is not internal or test. It goes through the same notification path as a real send (the
    recipient's language, preferences, one-click unsubscribe, delivery rows), and a test send can be
    repeated. Audit-logged (`lifecycle.test_send`). Requires staff + `campaigns.manage`.

    Args:
        key (SendAdminLifecycleTestKey):
        body (AdminLifecycleTestSendRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminLifecycleTestSend | Error
    """

    return sync_detailed(
        key=key,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    key: SendAdminLifecycleTestKey,
    *,
    client: AuthenticatedClient | Client,
    body: AdminLifecycleTestSendRequest,
) -> Response[AdminLifecycleTestSend | Error]:
    """Send one step, now, to one of OUR OWN organisations — the proof before switching on.

     Bypasses the switch, the cadence and the frequency cap, so it is REFUSED (422) for any organisation
    that is not internal or test. It goes through the same notification path as a real send (the
    recipient's language, preferences, one-click unsubscribe, delivery rows), and a test send can be
    repeated. Audit-logged (`lifecycle.test_send`). Requires staff + `campaigns.manage`.

    Args:
        key (SendAdminLifecycleTestKey):
        body (AdminLifecycleTestSendRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminLifecycleTestSend | Error]
    """

    kwargs = _get_kwargs(
        key=key,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    key: SendAdminLifecycleTestKey,
    *,
    client: AuthenticatedClient | Client,
    body: AdminLifecycleTestSendRequest,
) -> AdminLifecycleTestSend | Error | None:
    """Send one step, now, to one of OUR OWN organisations — the proof before switching on.

     Bypasses the switch, the cadence and the frequency cap, so it is REFUSED (422) for any organisation
    that is not internal or test. It goes through the same notification path as a real send (the
    recipient's language, preferences, one-click unsubscribe, delivery rows), and a test send can be
    repeated. Audit-logged (`lifecycle.test_send`). Requires staff + `campaigns.manage`.

    Args:
        key (SendAdminLifecycleTestKey):
        body (AdminLifecycleTestSendRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminLifecycleTestSend | Error
    """

    return (
        await asyncio_detailed(
            key=key,
            client=client,
            body=body,
        )
    ).parsed
