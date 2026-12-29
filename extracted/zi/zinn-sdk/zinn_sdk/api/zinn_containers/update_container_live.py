from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.container_live import ContainerLive
from ...models.error import Error
from ...models.update_container_live_body import UpdateContainerLiveBody
from ...types import Response


def _get_kwargs(
    app_id: UUID,
    *,
    body: UpdateContainerLiveBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/containers/{app_id}/live".format(
            app_id=quote(str(app_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | ContainerLive | Error | None:
    if response.status_code == 200:
        response_200 = ContainerLive.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 402:
        response_402 = cast(Any, None)
        return response_402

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
) -> Response[Any | ContainerLive | Error]:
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
    body: UpdateContainerLiveBody,
) -> Response[Any | ContainerLive | Error]:
    """Turn live updates on or off, or replace the app's send key.

     Gated on `hosting.deploy.manage`. Each change restarts the app once, which gives it (or takes away)
    `ZINN_LIVE_URL` and `ZINN_LIVE_KEY`. A replaced key stops at once. `409 LIVE_UNAVAILABLE` on a
    preview, a trial or a suspended app; turning them off always works.

    Args:
        app_id (UUID):
        body (UpdateContainerLiveBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | ContainerLive | Error]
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
    body: UpdateContainerLiveBody,
) -> Any | ContainerLive | Error | None:
    """Turn live updates on or off, or replace the app's send key.

     Gated on `hosting.deploy.manage`. Each change restarts the app once, which gives it (or takes away)
    `ZINN_LIVE_URL` and `ZINN_LIVE_KEY`. A replaced key stops at once. `409 LIVE_UNAVAILABLE` on a
    preview, a trial or a suspended app; turning them off always works.

    Args:
        app_id (UUID):
        body (UpdateContainerLiveBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | ContainerLive | Error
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
    body: UpdateContainerLiveBody,
) -> Response[Any | ContainerLive | Error]:
    """Turn live updates on or off, or replace the app's send key.

     Gated on `hosting.deploy.manage`. Each change restarts the app once, which gives it (or takes away)
    `ZINN_LIVE_URL` and `ZINN_LIVE_KEY`. A replaced key stops at once. `409 LIVE_UNAVAILABLE` on a
    preview, a trial or a suspended app; turning them off always works.

    Args:
        app_id (UUID):
        body (UpdateContainerLiveBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | ContainerLive | Error]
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
    body: UpdateContainerLiveBody,
) -> Any | ContainerLive | Error | None:
    """Turn live updates on or off, or replace the app's send key.

     Gated on `hosting.deploy.manage`. Each change restarts the app once, which gives it (or takes away)
    `ZINN_LIVE_URL` and `ZINN_LIVE_KEY`. A replaced key stops at once. `409 LIVE_UNAVAILABLE` on a
    preview, a trial or a suspended app; turning them off always works.

    Args:
        app_id (UUID):
        body (UpdateContainerLiveBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | ContainerLive | Error
    """

    return (
        await asyncio_detailed(
            app_id=app_id,
            client=client,
            body=body,
        )
    ).parsed
