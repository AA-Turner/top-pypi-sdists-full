from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.container_staging import ContainerStaging
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    app_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/containers/{app_id}/staging".format(
            app_id=quote(str(app_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ContainerStaging | Error | None:
    if response.status_code == 200:
        response_200 = ContainerStaging.from_dict(response.json())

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
) -> Response[ContainerStaging | Error]:
    """The app's staging copy, and what the copy still lacks.

     Gated on `sites.view`. `app` is null when there is no copy. One copy per app, on a paid plan
    (`available`). Secrets, variables of a database or a payment provider, the storage disk, cron jobs
    and workers are never copied; `needs_values` names the variables to set on the copy, `live_services`
    those it shares with the app.

    Args:
        app_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContainerStaging | Error]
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
) -> ContainerStaging | Error | None:
    """The app's staging copy, and what the copy still lacks.

     Gated on `sites.view`. `app` is null when there is no copy. One copy per app, on a paid plan
    (`available`). Secrets, variables of a database or a payment provider, the storage disk, cron jobs
    and workers are never copied; `needs_values` names the variables to set on the copy, `live_services`
    those it shares with the app.

    Args:
        app_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContainerStaging | Error
    """

    return sync_detailed(
        app_id=app_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[ContainerStaging | Error]:
    """The app's staging copy, and what the copy still lacks.

     Gated on `sites.view`. `app` is null when there is no copy. One copy per app, on a paid plan
    (`available`). Secrets, variables of a database or a payment provider, the storage disk, cron jobs
    and workers are never copied; `needs_values` names the variables to set on the copy, `live_services`
    those it shares with the app.

    Args:
        app_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContainerStaging | Error]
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
) -> ContainerStaging | Error | None:
    """The app's staging copy, and what the copy still lacks.

     Gated on `sites.view`. `app` is null when there is no copy. One copy per app, on a paid plan
    (`available`). Secrets, variables of a database or a payment provider, the storage disk, cron jobs
    and workers are never copied; `needs_values` names the variables to set on the copy, `live_services`
    those it shares with the app.

    Args:
        app_id (UUID):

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
        )
    ).parsed
