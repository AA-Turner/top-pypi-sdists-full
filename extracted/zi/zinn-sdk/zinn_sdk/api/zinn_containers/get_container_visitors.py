from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.container_visitors import ContainerVisitors
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    app_id: UUID,
    *,
    days: int | Unset = 30,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["days"] = days

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/containers/{app_id}/visitors".format(
            app_id=quote(str(app_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ContainerVisitors | Error | None:
    if response.status_code == 200:
        response_200 = ContainerVisitors.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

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
) -> Response[ContainerVisitors | Error]:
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
    days: int | Unset = 30,
) -> Response[ContainerVisitors | Error]:
    """People and crawlers that visited a container app, per day and per month.

     Gated on `sites.view`. One entry per UTC day since the app exists, oldest first. A day in which any
    hour could not be measured is `not_measured` and every figure is `null`; `null` never means nobody
    came. Today is `so_far` and holds the closed hours. `people` counts different visitors who opened a
    page, and can be `null` on a measured day. Daily figures are kept for 35 days. `months` holds the
    totals of each month, the current one included, for 24 months. A month nobody measured is left out.

    Args:
        app_id (UUID):
        days (int | Unset):  Default: 30.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContainerVisitors | Error]
    """

    kwargs = _get_kwargs(
        app_id=app_id,
        days=days,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    days: int | Unset = 30,
) -> ContainerVisitors | Error | None:
    """People and crawlers that visited a container app, per day and per month.

     Gated on `sites.view`. One entry per UTC day since the app exists, oldest first. A day in which any
    hour could not be measured is `not_measured` and every figure is `null`; `null` never means nobody
    came. Today is `so_far` and holds the closed hours. `people` counts different visitors who opened a
    page, and can be `null` on a measured day. Daily figures are kept for 35 days. `months` holds the
    totals of each month, the current one included, for 24 months. A month nobody measured is left out.

    Args:
        app_id (UUID):
        days (int | Unset):  Default: 30.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContainerVisitors | Error
    """

    return sync_detailed(
        app_id=app_id,
        client=client,
        days=days,
    ).parsed


async def asyncio_detailed(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    days: int | Unset = 30,
) -> Response[ContainerVisitors | Error]:
    """People and crawlers that visited a container app, per day and per month.

     Gated on `sites.view`. One entry per UTC day since the app exists, oldest first. A day in which any
    hour could not be measured is `not_measured` and every figure is `null`; `null` never means nobody
    came. Today is `so_far` and holds the closed hours. `people` counts different visitors who opened a
    page, and can be `null` on a measured day. Daily figures are kept for 35 days. `months` holds the
    totals of each month, the current one included, for 24 months. A month nobody measured is left out.

    Args:
        app_id (UUID):
        days (int | Unset):  Default: 30.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContainerVisitors | Error]
    """

    kwargs = _get_kwargs(
        app_id=app_id,
        days=days,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    days: int | Unset = 30,
) -> ContainerVisitors | Error | None:
    """People and crawlers that visited a container app, per day and per month.

     Gated on `sites.view`. One entry per UTC day since the app exists, oldest first. A day in which any
    hour could not be measured is `not_measured` and every figure is `null`; `null` never means nobody
    came. Today is `so_far` and holds the closed hours. `people` counts different visitors who opened a
    page, and can be `null` on a measured day. Daily figures are kept for 35 days. `months` holds the
    totals of each month, the current one included, for 24 months. A month nobody measured is left out.

    Args:
        app_id (UUID):
        days (int | Unset):  Default: 30.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContainerVisitors | Error
    """

    return (
        await asyncio_detailed(
            app_id=app_id,
            client=client,
            days=days,
        )
    ).parsed
