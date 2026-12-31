from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.compute_server_alert_rule import ComputeServerAlertRule
from ...models.compute_server_alert_rule_create import ComputeServerAlertRuleCreate
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    server_id: UUID,
    *,
    body: ComputeServerAlertRuleCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/compute/servers/{server_id}/alert-rules".format(
            server_id=quote(str(server_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ComputeServerAlertRule | Error | None:
    if response.status_code == 201:
        response_201 = ComputeServerAlertRule.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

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
) -> Response[ComputeServerAlertRule | Error]:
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
    body: ComputeServerAlertRuleCreate,
) -> Response[ComputeServerAlertRule | Error]:
    """Add an alert rule to your server.

     Adds one rule: `metric` (`cpu_percent`, `memory_used_percent` or `disk_used_percent`),
    `thresholdPercent` (1 to 100) and `forMinutes` (5 to 60). The platform checks every rule every 5
    minutes and e-mails the organisation once when the reading has stayed over the line for the whole
    window. Audit-logged. Requires `sites.restart`; `404` for a server that is not the caller's; `422`
    for a value out of range, a reading the server does not report (memory and disk need the in-server
    reader), a duplicate rule, more than 10 rules of your own, or a server that is not running.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeServerAlertRuleCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeServerAlertRule | Error]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ComputeServerAlertRuleCreate,
) -> ComputeServerAlertRule | Error | None:
    """Add an alert rule to your server.

     Adds one rule: `metric` (`cpu_percent`, `memory_used_percent` or `disk_used_percent`),
    `thresholdPercent` (1 to 100) and `forMinutes` (5 to 60). The platform checks every rule every 5
    minutes and e-mails the organisation once when the reading has stayed over the line for the whole
    window. Audit-logged. Requires `sites.restart`; `404` for a server that is not the caller's; `422`
    for a value out of range, a reading the server does not report (memory and disk need the in-server
    reader), a duplicate rule, more than 10 rules of your own, or a server that is not running.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeServerAlertRuleCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeServerAlertRule | Error
    """

    return sync_detailed(
        server_id=server_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ComputeServerAlertRuleCreate,
) -> Response[ComputeServerAlertRule | Error]:
    """Add an alert rule to your server.

     Adds one rule: `metric` (`cpu_percent`, `memory_used_percent` or `disk_used_percent`),
    `thresholdPercent` (1 to 100) and `forMinutes` (5 to 60). The platform checks every rule every 5
    minutes and e-mails the organisation once when the reading has stayed over the line for the whole
    window. Audit-logged. Requires `sites.restart`; `404` for a server that is not the caller's; `422`
    for a value out of range, a reading the server does not report (memory and disk need the in-server
    reader), a duplicate rule, more than 10 rules of your own, or a server that is not running.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeServerAlertRuleCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeServerAlertRule | Error]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ComputeServerAlertRuleCreate,
) -> ComputeServerAlertRule | Error | None:
    """Add an alert rule to your server.

     Adds one rule: `metric` (`cpu_percent`, `memory_used_percent` or `disk_used_percent`),
    `thresholdPercent` (1 to 100) and `forMinutes` (5 to 60). The platform checks every rule every 5
    minutes and e-mails the organisation once when the reading has stayed over the line for the whole
    window. Audit-logged. Requires `sites.restart`; `404` for a server that is not the caller's; `422`
    for a value out of range, a reading the server does not report (memory and disk need the in-server
    reader), a duplicate rule, more than 10 rules of your own, or a server that is not running.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeServerAlertRuleCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeServerAlertRule | Error
    """

    return (
        await asyncio_detailed(
            server_id=server_id,
            client=client,
            body=body,
        )
    ).parsed
