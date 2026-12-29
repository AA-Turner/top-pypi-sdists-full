from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.container_addons import ContainerAddons
from ...models.enable_container_uptime_body import EnableContainerUptimeBody
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    app_id: UUID,
    *,
    body: EnableContainerUptimeBody | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/containers/{app_id}/addons/uptime".format(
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
) -> ContainerAddons | Error | None:
    if response.status_code == 200:
        response_200 = ContainerAddons.from_dict(response.json())

        return response_200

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

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ContainerAddons | Error]:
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
    body: EnableContainerUptimeBody | Unset = UNSET,
) -> Response[ContainerAddons | Error]:
    """Watch a paid app and give it a status page.

     Gated on `hosting.deploy.manage` and `uptime.manage`. Makes a monitor for the app's own domain (or
    its app address) and a status page, public unless `public_page` is false (then its address answers
    404 until it is published), using the account's monitor allowance. Idempotent: a second call changes
    nothing, and a paused monitor is started again. `402 UPTIME_FREE_PLAN` on the free plan, `422
    UPTIME_LIMIT` when the monitor allowance is used up, `422 UPTIME_STATUS_PAGE` when the page is
    refused. To switch it off, delete the monitor and the page through `/v1/uptime`. Deleting the app
    deletes the monitor; moving the app to the free plan switches it off and keeps it.

    Args:
        app_id (UUID):
        body (EnableContainerUptimeBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContainerAddons | Error]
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
    body: EnableContainerUptimeBody | Unset = UNSET,
) -> ContainerAddons | Error | None:
    """Watch a paid app and give it a status page.

     Gated on `hosting.deploy.manage` and `uptime.manage`. Makes a monitor for the app's own domain (or
    its app address) and a status page, public unless `public_page` is false (then its address answers
    404 until it is published), using the account's monitor allowance. Idempotent: a second call changes
    nothing, and a paused monitor is started again. `402 UPTIME_FREE_PLAN` on the free plan, `422
    UPTIME_LIMIT` when the monitor allowance is used up, `422 UPTIME_STATUS_PAGE` when the page is
    refused. To switch it off, delete the monitor and the page through `/v1/uptime`. Deleting the app
    deletes the monitor; moving the app to the free plan switches it off and keeps it.

    Args:
        app_id (UUID):
        body (EnableContainerUptimeBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContainerAddons | Error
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
    body: EnableContainerUptimeBody | Unset = UNSET,
) -> Response[ContainerAddons | Error]:
    """Watch a paid app and give it a status page.

     Gated on `hosting.deploy.manage` and `uptime.manage`. Makes a monitor for the app's own domain (or
    its app address) and a status page, public unless `public_page` is false (then its address answers
    404 until it is published), using the account's monitor allowance. Idempotent: a second call changes
    nothing, and a paused monitor is started again. `402 UPTIME_FREE_PLAN` on the free plan, `422
    UPTIME_LIMIT` when the monitor allowance is used up, `422 UPTIME_STATUS_PAGE` when the page is
    refused. To switch it off, delete the monitor and the page through `/v1/uptime`. Deleting the app
    deletes the monitor; moving the app to the free plan switches it off and keeps it.

    Args:
        app_id (UUID):
        body (EnableContainerUptimeBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContainerAddons | Error]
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
    body: EnableContainerUptimeBody | Unset = UNSET,
) -> ContainerAddons | Error | None:
    """Watch a paid app and give it a status page.

     Gated on `hosting.deploy.manage` and `uptime.manage`. Makes a monitor for the app's own domain (or
    its app address) and a status page, public unless `public_page` is false (then its address answers
    404 until it is published), using the account's monitor allowance. Idempotent: a second call changes
    nothing, and a paused monitor is started again. `402 UPTIME_FREE_PLAN` on the free plan, `422
    UPTIME_LIMIT` when the monitor allowance is used up, `422 UPTIME_STATUS_PAGE` when the page is
    refused. To switch it off, delete the monitor and the page through `/v1/uptime`. Deleting the app
    deletes the monitor; moving the app to the free plan switches it off and keeps it.

    Args:
        app_id (UUID):
        body (EnableContainerUptimeBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContainerAddons | Error
    """

    return (
        await asyncio_detailed(
            app_id=app_id,
            client=client,
            body=body,
        )
    ).parsed
