from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.open_container_console_response_201 import OpenContainerConsoleResponse201
from ...types import Response


def _get_kwargs(
    app_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/containers/{app_id}/console".format(
            app_id=quote(str(app_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | OpenContainerConsoleResponse201 | None:
    if response.status_code == 201:
        response_201 = OpenContainerConsoleResponse201.from_dict(response.json())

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

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | OpenContainerConsoleResponse201]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | OpenContainerConsoleResponse201]:
    """A single-use ticket for the web console into a running app.

     Gated on `hosting.deploy.manage` (ZDQ-03 b) AND on the caller being an owner or admin (`owner`,
    `super_admin`, `manager`) of the app's org OR of a true reseller ancestor of it: anyone else gets
    403 `CONSOLE_OWNERS_ONLY`, and an API key never opens a console. A running app with no ready pod yet
    answers 409 `FILES_NOT_READY` (it names the app's port). Role and running state are checked again
    when the ticket is redeemed. The ticket is valid for 60 seconds and once; the browser opens
    `wss://<api host><path>` and sends `{"type":"auth","ticket":…,"cols":…,"rows":…}` as its first
    message. The shell runs in the app's own container when its image has `/bin/sh`, otherwise in a
    tools shell with the app's user, opened in the app's files. The session is audit-logged when it
    opens and closes (duration and bytes, never keystrokes or output). One hour at most, 15 minutes
    idle.

    Args:
        app_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | OpenContainerConsoleResponse201]
    """

    kwargs = _get_kwargs(
        app_id=app_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | OpenContainerConsoleResponse201 | None:
    """A single-use ticket for the web console into a running app.

     Gated on `hosting.deploy.manage` (ZDQ-03 b) AND on the caller being an owner or admin (`owner`,
    `super_admin`, `manager`) of the app's org OR of a true reseller ancestor of it: anyone else gets
    403 `CONSOLE_OWNERS_ONLY`, and an API key never opens a console. A running app with no ready pod yet
    answers 409 `FILES_NOT_READY` (it names the app's port). Role and running state are checked again
    when the ticket is redeemed. The ticket is valid for 60 seconds and once; the browser opens
    `wss://<api host><path>` and sends `{"type":"auth","ticket":…,"cols":…,"rows":…}` as its first
    message. The shell runs in the app's own container when its image has `/bin/sh`, otherwise in a
    tools shell with the app's user, opened in the app's files. The session is audit-logged when it
    opens and closes (duration and bytes, never keystrokes or output). One hour at most, 15 minutes
    idle.

    Args:
        app_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | OpenContainerConsoleResponse201
    """

    return sync_detailed(
        app_id=app_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | OpenContainerConsoleResponse201]:
    """A single-use ticket for the web console into a running app.

     Gated on `hosting.deploy.manage` (ZDQ-03 b) AND on the caller being an owner or admin (`owner`,
    `super_admin`, `manager`) of the app's org OR of a true reseller ancestor of it: anyone else gets
    403 `CONSOLE_OWNERS_ONLY`, and an API key never opens a console. A running app with no ready pod yet
    answers 409 `FILES_NOT_READY` (it names the app's port). Role and running state are checked again
    when the ticket is redeemed. The ticket is valid for 60 seconds and once; the browser opens
    `wss://<api host><path>` and sends `{"type":"auth","ticket":…,"cols":…,"rows":…}` as its first
    message. The shell runs in the app's own container when its image has `/bin/sh`, otherwise in a
    tools shell with the app's user, opened in the app's files. The session is audit-logged when it
    opens and closes (duration and bytes, never keystrokes or output). One hour at most, 15 minutes
    idle.

    Args:
        app_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | OpenContainerConsoleResponse201]
    """

    kwargs = _get_kwargs(
        app_id=app_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | OpenContainerConsoleResponse201 | None:
    """A single-use ticket for the web console into a running app.

     Gated on `hosting.deploy.manage` (ZDQ-03 b) AND on the caller being an owner or admin (`owner`,
    `super_admin`, `manager`) of the app's org OR of a true reseller ancestor of it: anyone else gets
    403 `CONSOLE_OWNERS_ONLY`, and an API key never opens a console. A running app with no ready pod yet
    answers 409 `FILES_NOT_READY` (it names the app's port). Role and running state are checked again
    when the ticket is redeemed. The ticket is valid for 60 seconds and once; the browser opens
    `wss://<api host><path>` and sends `{"type":"auth","ticket":…,"cols":…,"rows":…}` as its first
    message. The shell runs in the app's own container when its image has `/bin/sh`, otherwise in a
    tools shell with the app's user, opened in the app's files. The session is audit-logged when it
    opens and closes (duration and bytes, never keystrokes or output). One hour at most, 15 minutes
    idle.

    Args:
        app_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | OpenContainerConsoleResponse201
    """

    return (
        await asyncio_detailed(
            app_id=app_id,
            client=client,
        )
    ).parsed
