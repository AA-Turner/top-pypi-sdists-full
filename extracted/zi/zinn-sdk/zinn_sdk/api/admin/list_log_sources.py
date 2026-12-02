from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.log_sources import LogSources
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/logs/sources",
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | LogSources | None:
    if response.status_code == 200:
        response_200 = LogSources.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | LogSources]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | LogSources]:
    """The sources and bounds the log screen offers (staff).

     Label values Loki currently holds, so the console offers real namespaces, boxes and jobs instead of
    a text box. Requires staff + `ops.logs.read`.

    Values come from Loki over the last 24 hours, which is wider than the query window on purpose: a box
    that was quiet for the last hour must still appear, or its absence from the picker reads as "that
    box has no logs".

    `site` is not, and will never be, a selectable label. A Loki stream per site is the documented
    failure mode at this scale, so the site lives in the log LINE and is reached with the free-text
    filter (see `engine/observability/queries.py`).

    Not audit-logged: it returns the names of sources, never a line of anyone's data.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | LogSources]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | LogSources | None:
    """The sources and bounds the log screen offers (staff).

     Label values Loki currently holds, so the console offers real namespaces, boxes and jobs instead of
    a text box. Requires staff + `ops.logs.read`.

    Values come from Loki over the last 24 hours, which is wider than the query window on purpose: a box
    that was quiet for the last hour must still appear, or its absence from the picker reads as "that
    box has no logs".

    `site` is not, and will never be, a selectable label. A Loki stream per site is the documented
    failure mode at this scale, so the site lives in the log LINE and is reached with the free-text
    filter (see `engine/observability/queries.py`).

    Not audit-logged: it returns the names of sources, never a line of anyone's data.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | LogSources
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | LogSources]:
    """The sources and bounds the log screen offers (staff).

     Label values Loki currently holds, so the console offers real namespaces, boxes and jobs instead of
    a text box. Requires staff + `ops.logs.read`.

    Values come from Loki over the last 24 hours, which is wider than the query window on purpose: a box
    that was quiet for the last hour must still appear, or its absence from the picker reads as "that
    box has no logs".

    `site` is not, and will never be, a selectable label. A Loki stream per site is the documented
    failure mode at this scale, so the site lives in the log LINE and is reached with the free-text
    filter (see `engine/observability/queries.py`).

    Not audit-logged: it returns the names of sources, never a line of anyone's data.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | LogSources]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | LogSources | None:
    """The sources and bounds the log screen offers (staff).

     Label values Loki currently holds, so the console offers real namespaces, boxes and jobs instead of
    a text box. Requires staff + `ops.logs.read`.

    Values come from Loki over the last 24 hours, which is wider than the query window on purpose: a box
    that was quiet for the last hour must still appear, or its absence from the picker reads as "that
    box has no logs".

    `site` is not, and will never be, a selectable label. A Loki stream per site is the documented
    failure mode at this scale, so the site lives in the log LINE and is reached with the free-text
    filter (see `engine/observability/queries.py`).

    Not audit-logged: it returns the names of sources, never a line of anyone's data.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | LogSources
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
