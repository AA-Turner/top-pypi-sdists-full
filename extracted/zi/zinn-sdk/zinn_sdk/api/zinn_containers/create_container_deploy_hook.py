from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.create_container_deploy_hook_response_201 import CreateContainerDeployHookResponse201
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    app_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/containers/{app_id}/deploy-hook".format(
            app_id=quote(str(app_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> CreateContainerDeployHookResponse201 | Error | None:
    if response.status_code == 201:
        response_201 = CreateContainerDeployHookResponse201.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[CreateContainerDeployHookResponse201 | Error]:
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
) -> Response[CreateContainerDeployHookResponse201 | Error]:
    """Make (or replace) the app's deploy hook, a secret URL that rebuilds and deploys it.

     Gated on `hosting.deploy.manage` (, ZDQ-04 S4). The answer carries the hook `url` ONCE: only the
    token's SHA-256 is kept, so copy it now. Calling this again makes a new URL and the old one stops at
    once (`replaced: true`). A `POST` to the URL (`callContainerDeployHook`) rebuilds the app from its
    last git source and deploys it. Audit-logged (`container.deploy_hook_created` /
    `container.deploy_hook_rotated`).

    Args:
        app_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CreateContainerDeployHookResponse201 | Error]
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
) -> CreateContainerDeployHookResponse201 | Error | None:
    """Make (or replace) the app's deploy hook, a secret URL that rebuilds and deploys it.

     Gated on `hosting.deploy.manage` (, ZDQ-04 S4). The answer carries the hook `url` ONCE: only the
    token's SHA-256 is kept, so copy it now. Calling this again makes a new URL and the old one stops at
    once (`replaced: true`). A `POST` to the URL (`callContainerDeployHook`) rebuilds the app from its
    last git source and deploys it. Audit-logged (`container.deploy_hook_created` /
    `container.deploy_hook_rotated`).

    Args:
        app_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CreateContainerDeployHookResponse201 | Error
    """

    return sync_detailed(
        app_id=app_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[CreateContainerDeployHookResponse201 | Error]:
    """Make (or replace) the app's deploy hook, a secret URL that rebuilds and deploys it.

     Gated on `hosting.deploy.manage` (, ZDQ-04 S4). The answer carries the hook `url` ONCE: only the
    token's SHA-256 is kept, so copy it now. Calling this again makes a new URL and the old one stops at
    once (`replaced: true`). A `POST` to the URL (`callContainerDeployHook`) rebuilds the app from its
    last git source and deploys it. Audit-logged (`container.deploy_hook_created` /
    `container.deploy_hook_rotated`).

    Args:
        app_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CreateContainerDeployHookResponse201 | Error]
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
) -> CreateContainerDeployHookResponse201 | Error | None:
    """Make (or replace) the app's deploy hook, a secret URL that rebuilds and deploys it.

     Gated on `hosting.deploy.manage` (, ZDQ-04 S4). The answer carries the hook `url` ONCE: only the
    token's SHA-256 is kept, so copy it now. Calling this again makes a new URL and the old one stops at
    once (`replaced: true`). A `POST` to the URL (`callContainerDeployHook`) rebuilds the app from its
    last git source and deploys it. Audit-logged (`container.deploy_hook_created` /
    `container.deploy_hook_rotated`).

    Args:
        app_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CreateContainerDeployHookResponse201 | Error
    """

    return (
        await asyncio_detailed(
            app_id=app_id,
            client=client,
        )
    ).parsed
