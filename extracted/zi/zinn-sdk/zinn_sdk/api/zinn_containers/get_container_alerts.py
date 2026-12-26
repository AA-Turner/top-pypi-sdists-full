from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.container_alert_routing import ContainerAlertRouting
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    app_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/containers/{app_id}/alerts".format(
            app_id=quote(str(app_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ContainerAlertRouting | Error | None:
    if response.status_code == 200:
        response_200 = ContainerAlertRouting.from_dict(response.json())

        return response_200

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
) -> Response[ContainerAlertRouting | Error]:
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
) -> Response[ContainerAlertRouting | Error]:
    """Which channels get this app's alerts.

     ZDQ-06c. Gated on `hosting.deploy.manage`. The org's verified notification destinations (Slack,
    Discord, Telegram, signed webhook) this app's `compute.container_app_down`,
    `compute.container_app_up`, `compute.container_deploy_failed` and `compute.container_deployed`
    alerts go to. Empty `connection_ids` = every routed channel. `email` = members are also e-mailed,
    except for `compute.container_deployed`, which only channels get.

    Args:
        app_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContainerAlertRouting | Error]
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
) -> ContainerAlertRouting | Error | None:
    """Which channels get this app's alerts.

     ZDQ-06c. Gated on `hosting.deploy.manage`. The org's verified notification destinations (Slack,
    Discord, Telegram, signed webhook) this app's `compute.container_app_down`,
    `compute.container_app_up`, `compute.container_deploy_failed` and `compute.container_deployed`
    alerts go to. Empty `connection_ids` = every routed channel. `email` = members are also e-mailed,
    except for `compute.container_deployed`, which only channels get.

    Args:
        app_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContainerAlertRouting | Error
    """

    return sync_detailed(
        app_id=app_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[ContainerAlertRouting | Error]:
    """Which channels get this app's alerts.

     ZDQ-06c. Gated on `hosting.deploy.manage`. The org's verified notification destinations (Slack,
    Discord, Telegram, signed webhook) this app's `compute.container_app_down`,
    `compute.container_app_up`, `compute.container_deploy_failed` and `compute.container_deployed`
    alerts go to. Empty `connection_ids` = every routed channel. `email` = members are also e-mailed,
    except for `compute.container_deployed`, which only channels get.

    Args:
        app_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContainerAlertRouting | Error]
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
) -> ContainerAlertRouting | Error | None:
    """Which channels get this app's alerts.

     ZDQ-06c. Gated on `hosting.deploy.manage`. The org's verified notification destinations (Slack,
    Discord, Telegram, signed webhook) this app's `compute.container_app_down`,
    `compute.container_app_up`, `compute.container_deploy_failed` and `compute.container_deployed`
    alerts go to. Empty `connection_ids` = every routed channel. `email` = members are also e-mailed,
    except for `compute.container_deployed`, which only channels get.

    Args:
        app_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContainerAlertRouting | Error
    """

    return (
        await asyncio_detailed(
            app_id=app_id,
            client=client,
        )
    ).parsed
