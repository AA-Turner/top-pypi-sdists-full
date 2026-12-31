from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_compute_server_alert_rules_response_200 import ListComputeServerAlertRulesResponse200
from ...types import Response


def _get_kwargs(
    server_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/compute/servers/{server_id}/alert-rules".format(
            server_id=quote(str(server_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListComputeServerAlertRulesResponse200 | None:
    if response.status_code == 200:
        response_200 = ListComputeServerAlertRulesResponse200.from_dict(response.json())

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
) -> Response[Error | ListComputeServerAlertRulesResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListComputeServerAlertRulesResponse200]:
    """The alert rules on your server.

     The rules that e-mail you when a reading stays over a line for a while, for example CPU over 90
    percent for 10 minutes. Most servers that report their disk start with two rules the platform adds
    once: disk over 80 and over 95 percent for 15 minutes. They can be paused or deleted like any other.
    `firingSince` is set while a rule is over its line and has already told you (one message per
    episode; it clears when the reading drops back). Requires `sites.view`; `404` for a server that is
    not the caller's or not built by the platform.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListComputeServerAlertRulesResponse200]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | ListComputeServerAlertRulesResponse200 | None:
    """The alert rules on your server.

     The rules that e-mail you when a reading stays over a line for a while, for example CPU over 90
    percent for 10 minutes. Most servers that report their disk start with two rules the platform adds
    once: disk over 80 and over 95 percent for 15 minutes. They can be paused or deleted like any other.
    `firingSince` is set while a rule is over its line and has already told you (one message per
    episode; it clears when the reading drops back). Requires `sites.view`; `404` for a server that is
    not the caller's or not built by the platform.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListComputeServerAlertRulesResponse200
    """

    return sync_detailed(
        server_id=server_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListComputeServerAlertRulesResponse200]:
    """The alert rules on your server.

     The rules that e-mail you when a reading stays over a line for a while, for example CPU over 90
    percent for 10 minutes. Most servers that report their disk start with two rules the platform adds
    once: disk over 80 and over 95 percent for 15 minutes. They can be paused or deleted like any other.
    `firingSince` is set while a rule is over its line and has already told you (one message per
    episode; it clears when the reading drops back). Requires `sites.view`; `404` for a server that is
    not the caller's or not built by the platform.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListComputeServerAlertRulesResponse200]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | ListComputeServerAlertRulesResponse200 | None:
    """The alert rules on your server.

     The rules that e-mail you when a reading stays over a line for a while, for example CPU over 90
    percent for 10 minutes. Most servers that report their disk start with two rules the platform adds
    once: disk over 80 and over 95 percent for 15 minutes. They can be paused or deleted like any other.
    `firingSince` is set while a rule is over its line and has already told you (one message per
    episode; it clears when the reading drops back). Requires `sites.view`; `404` for a server that is
    not the caller's or not built by the platform.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListComputeServerAlertRulesResponse200
    """

    return (
        await asyncio_detailed(
            server_id=server_id,
            client=client,
        )
    ).parsed
