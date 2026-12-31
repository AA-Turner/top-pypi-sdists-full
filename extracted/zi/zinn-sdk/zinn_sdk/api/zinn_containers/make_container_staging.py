from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.container_staging import ContainerStaging
from ...models.error import Error
from ...models.make_container_staging_body import MakeContainerStagingBody
from ...types import UNSET, Response, Unset


def _get_kwargs(
    app_id: UUID,
    *,
    body: MakeContainerStagingBody | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/containers/{app_id}/staging".format(
            app_id=quote(str(app_id), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ContainerStaging | Error | None:
    if response.status_code == 202:
        response_202 = ContainerStaging.from_dict(response.json())

        return response_202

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

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ContainerStaging | Error]:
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
    body: MakeContainerStagingBody | Unset = UNSET,
) -> Response[ContainerStaging | Error]:
    """Make the app's staging copy, or bring it up to date.

     Gated on `hosting.deploy.manage`. Without `branch` the copy runs the version that is live on the app
    now; with it, a build of that branch of the app's repository. The app itself, its data and its
    domains are not touched. The copy costs nothing extra.

    Args:
        app_id (UUID):
        body (MakeContainerStagingBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContainerStaging | Error]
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
    body: MakeContainerStagingBody | Unset = UNSET,
) -> ContainerStaging | Error | None:
    """Make the app's staging copy, or bring it up to date.

     Gated on `hosting.deploy.manage`. Without `branch` the copy runs the version that is live on the app
    now; with it, a build of that branch of the app's repository. The app itself, its data and its
    domains are not touched. The copy costs nothing extra.

    Args:
        app_id (UUID):
        body (MakeContainerStagingBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContainerStaging | Error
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
    body: MakeContainerStagingBody | Unset = UNSET,
) -> Response[ContainerStaging | Error]:
    """Make the app's staging copy, or bring it up to date.

     Gated on `hosting.deploy.manage`. Without `branch` the copy runs the version that is live on the app
    now; with it, a build of that branch of the app's repository. The app itself, its data and its
    domains are not touched. The copy costs nothing extra.

    Args:
        app_id (UUID):
        body (MakeContainerStagingBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContainerStaging | Error]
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
    body: MakeContainerStagingBody | Unset = UNSET,
) -> ContainerStaging | Error | None:
    """Make the app's staging copy, or bring it up to date.

     Gated on `hosting.deploy.manage`. Without `branch` the copy runs the version that is live on the app
    now; with it, a build of that branch of the app's repository. The app itself, its data and its
    domains are not touched. The copy costs nothing extra.

    Args:
        app_id (UUID):
        body (MakeContainerStagingBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContainerStaging | Error
    """

    return (
        await asyncio_detailed(
            app_id=app_id,
            client=client,
            body=body,
        )
    ).parsed
