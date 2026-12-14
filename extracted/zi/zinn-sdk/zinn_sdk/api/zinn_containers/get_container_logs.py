from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.container_logs import ContainerLogs
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    app_id: UUID,
    *,
    lines: int | Unset = 200,
    previous: bool | Unset = False,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["lines"] = lines

    params["previous"] = previous

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/containers/{app_id}/logs".format(
            app_id=quote(str(app_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> ContainerLogs | Error | None:
    if response.status_code == 200:
        response_200 = ContainerLogs.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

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
) -> Response[ContainerLogs | Error]:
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
    lines: int | Unset = 200,
    previous: bool | Unset = False,
) -> Response[ContainerLogs | Error]:
    """The tail of a container app's live output, per pod.

     Gated on `sites.view`. Read from the cluster on each request and never stored. Each pod's text is
    the last `lines` lines (clamped to 1..1000; a non-number reads 200), cut at 256 KiB, each line
    prefixed with its RFC 3339 timestamp. `previous=true` reads each pod's last crashed run, which is
    what a crash-looping app needs. A pod with no output yet answers an empty `text`. A cluster that
    cannot be reached answers 503: retry.

    Args:
        app_id (UUID):
        lines (int | Unset):  Default: 200.
        previous (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContainerLogs | Error]
    """

    kwargs = _get_kwargs(
        app_id=app_id,
        lines=lines,
        previous=previous,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    lines: int | Unset = 200,
    previous: bool | Unset = False,
) -> ContainerLogs | Error | None:
    """The tail of a container app's live output, per pod.

     Gated on `sites.view`. Read from the cluster on each request and never stored. Each pod's text is
    the last `lines` lines (clamped to 1..1000; a non-number reads 200), cut at 256 KiB, each line
    prefixed with its RFC 3339 timestamp. `previous=true` reads each pod's last crashed run, which is
    what a crash-looping app needs. A pod with no output yet answers an empty `text`. A cluster that
    cannot be reached answers 503: retry.

    Args:
        app_id (UUID):
        lines (int | Unset):  Default: 200.
        previous (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContainerLogs | Error
    """

    return sync_detailed(
        app_id=app_id,
        client=client,
        lines=lines,
        previous=previous,
    ).parsed


async def asyncio_detailed(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    lines: int | Unset = 200,
    previous: bool | Unset = False,
) -> Response[ContainerLogs | Error]:
    """The tail of a container app's live output, per pod.

     Gated on `sites.view`. Read from the cluster on each request and never stored. Each pod's text is
    the last `lines` lines (clamped to 1..1000; a non-number reads 200), cut at 256 KiB, each line
    prefixed with its RFC 3339 timestamp. `previous=true` reads each pod's last crashed run, which is
    what a crash-looping app needs. A pod with no output yet answers an empty `text`. A cluster that
    cannot be reached answers 503: retry.

    Args:
        app_id (UUID):
        lines (int | Unset):  Default: 200.
        previous (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContainerLogs | Error]
    """

    kwargs = _get_kwargs(
        app_id=app_id,
        lines=lines,
        previous=previous,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    lines: int | Unset = 200,
    previous: bool | Unset = False,
) -> ContainerLogs | Error | None:
    """The tail of a container app's live output, per pod.

     Gated on `sites.view`. Read from the cluster on each request and never stored. Each pod's text is
    the last `lines` lines (clamped to 1..1000; a non-number reads 200), cut at 256 KiB, each line
    prefixed with its RFC 3339 timestamp. `previous=true` reads each pod's last crashed run, which is
    what a crash-looping app needs. A pod with no output yet answers an empty `text`. A cluster that
    cannot be reached answers 503: retry.

    Args:
        app_id (UUID):
        lines (int | Unset):  Default: 200.
        previous (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContainerLogs | Error
    """

    return (
        await asyncio_detailed(
            app_id=app_id,
            client=client,
            lines=lines,
            previous=previous,
        )
    ).parsed
