from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.container_app import ContainerApp
from ...models.error import Error
from ...models.set_container_secrets_body import SetContainerSecretsBody
from ...types import Response


def _get_kwargs(
    app_id: UUID,
    *,
    body: SetContainerSecretsBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/containers/{app_id}/secrets".format(
            app_id=quote(str(app_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> ContainerApp | Error | None:
    if response.status_code == 200:
        response_200 = ContainerApp.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())

        return response_400

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 402:
        response_402 = Error.from_dict(response.json())

        return response_402

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ContainerApp | Error]:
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
    body: SetContainerSecretsBody,
) -> Response[ContainerApp | Error]:
    """Set and remove secret environment variables (values are write-only).

     Gated on `hosting.deploy.manage`. Values are written to the app's cluster Secret by the deploy
    worker (they cross the queue sealed, never in plain text) and are never stored by the engine nor
    returned by any call; the app keeps the names in `secret_names`. An app with a release gets a new
    release, applied after the write. If the write fails the app shows `failed` with "save them again"
    in `status_detail`.

    Args:
        app_id (UUID):
        body (SetContainerSecretsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContainerApp | Error]
    """

    kwargs = _get_kwargs(
        app_id=app_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SetContainerSecretsBody,
) -> ContainerApp | Error | None:
    """Set and remove secret environment variables (values are write-only).

     Gated on `hosting.deploy.manage`. Values are written to the app's cluster Secret by the deploy
    worker (they cross the queue sealed, never in plain text) and are never stored by the engine nor
    returned by any call; the app keeps the names in `secret_names`. An app with a release gets a new
    release, applied after the write. If the write fails the app shows `failed` with "save them again"
    in `status_detail`.

    Args:
        app_id (UUID):
        body (SetContainerSecretsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContainerApp | Error
    """

    return sync_detailed(
        app_id=app_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SetContainerSecretsBody,
) -> Response[ContainerApp | Error]:
    """Set and remove secret environment variables (values are write-only).

     Gated on `hosting.deploy.manage`. Values are written to the app's cluster Secret by the deploy
    worker (they cross the queue sealed, never in plain text) and are never stored by the engine nor
    returned by any call; the app keeps the names in `secret_names`. An app with a release gets a new
    release, applied after the write. If the write fails the app shows `failed` with "save them again"
    in `status_detail`.

    Args:
        app_id (UUID):
        body (SetContainerSecretsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContainerApp | Error]
    """

    kwargs = _get_kwargs(
        app_id=app_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SetContainerSecretsBody,
) -> ContainerApp | Error | None:
    """Set and remove secret environment variables (values are write-only).

     Gated on `hosting.deploy.manage`. Values are written to the app's cluster Secret by the deploy
    worker (they cross the queue sealed, never in plain text) and are never stored by the engine nor
    returned by any call; the app keeps the names in `secret_names`. An app with a release gets a new
    release, applied after the write. If the write fails the app shows `failed` with "save them again"
    in `status_detail`.

    Args:
        app_id (UUID):
        body (SetContainerSecretsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContainerApp | Error
    """

    return (
        await asyncio_detailed(
            app_id=app_id,
            client=client,
            body=body,
        )
    ).parsed
