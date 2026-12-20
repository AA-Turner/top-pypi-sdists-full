from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.uptime_heartbeat_ping import UptimeHeartbeatPing
from ...types import Response


def _get_kwargs(
    token: str,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/uptime/heartbeat/{token}".format(
            token=quote(str(token), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | UptimeHeartbeatPing | None:
    if response.status_code == 200:
        response_200 = UptimeHeartbeatPing.from_dict(response.json())

        return response_200

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | UptimeHeartbeatPing]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    token: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | UptimeHeartbeatPing]:
    """A scheduled job says it has run (anonymous; the token is the credential).

     Marks the heartbeat monitor UP and moves its due time to now + period + grace; a monitor that was
    DOWN recovers and the recovery alert is sent. An unknown or paused token is 404. Throttled per
    client address.

    Args:
        token (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | UptimeHeartbeatPing]
    """

    kwargs = _get_kwargs(
        token=token,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    token: str,
    *,
    client: AuthenticatedClient | Client,
) -> Error | UptimeHeartbeatPing | None:
    """A scheduled job says it has run (anonymous; the token is the credential).

     Marks the heartbeat monitor UP and moves its due time to now + period + grace; a monitor that was
    DOWN recovers and the recovery alert is sent. An unknown or paused token is 404. Throttled per
    client address.

    Args:
        token (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | UptimeHeartbeatPing
    """

    return sync_detailed(
        token=token,
        client=client,
    ).parsed


async def asyncio_detailed(
    token: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | UptimeHeartbeatPing]:
    """A scheduled job says it has run (anonymous; the token is the credential).

     Marks the heartbeat monitor UP and moves its due time to now + period + grace; a monitor that was
    DOWN recovers and the recovery alert is sent. An unknown or paused token is 404. Throttled per
    client address.

    Args:
        token (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | UptimeHeartbeatPing]
    """

    kwargs = _get_kwargs(
        token=token,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    token: str,
    *,
    client: AuthenticatedClient | Client,
) -> Error | UptimeHeartbeatPing | None:
    """A scheduled job says it has run (anonymous; the token is the credential).

     Marks the heartbeat monitor UP and moves its due time to now + period + grace; a monitor that was
    DOWN recovers and the recovery alert is sent. An unknown or paused token is 404. Throttled per
    client address.

    Args:
        token (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | UptimeHeartbeatPing
    """

    return (
        await asyncio_detailed(
            token=token,
            client=client,
        )
    ).parsed
