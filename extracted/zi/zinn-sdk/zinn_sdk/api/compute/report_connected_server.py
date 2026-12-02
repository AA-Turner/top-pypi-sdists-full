from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.connect_refusal import ConnectRefusal
from ...models.error import Error
from ...models.report_connected_server_body import ReportConnectedServerBody
from ...models.report_connected_server_response_200 import ReportConnectedServerResponse200
from ...types import Response


def _get_kwargs(
    *,
    body: ReportConnectedServerBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/connect/report",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ConnectRefusal | Error | ReportConnectedServerResponse200 | None:
    if response.status_code == 200:
        response_200 = ReportConnectedServerResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = ConnectRefusal.from_dict(response.json())

        return response_400

    if response.status_code == 401:
        response_401 = ConnectRefusal.from_dict(response.json())

        return response_401

    if response.status_code == 410:
        response_410 = ConnectRefusal.from_dict(response.json())

        return response_410

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ConnectRefusal | Error | ReportConnectedServerResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ReportConnectedServerBody,
) -> Response[ConnectRefusal | Error | ReportConnectedServerResponse200]:
    """A connected machine's 5-minute report (machine-to-engine).

     `Authorization: Bearer <agent token>`. `managed` is false while management is paused for non-payment
    (the machine itself is never touched). `410 gone` once the customer disconnected it: the agent
    removes its own files. Throttled `connect-agent` 60/min.

    Args:
        body (ReportConnectedServerBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ConnectRefusal | Error | ReportConnectedServerResponse200]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: ReportConnectedServerBody,
) -> ConnectRefusal | Error | ReportConnectedServerResponse200 | None:
    """A connected machine's 5-minute report (machine-to-engine).

     `Authorization: Bearer <agent token>`. `managed` is false while management is paused for non-payment
    (the machine itself is never touched). `410 gone` once the customer disconnected it: the agent
    removes its own files. Throttled `connect-agent` 60/min.

    Args:
        body (ReportConnectedServerBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ConnectRefusal | Error | ReportConnectedServerResponse200
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ReportConnectedServerBody,
) -> Response[ConnectRefusal | Error | ReportConnectedServerResponse200]:
    """A connected machine's 5-minute report (machine-to-engine).

     `Authorization: Bearer <agent token>`. `managed` is false while management is paused for non-payment
    (the machine itself is never touched). `410 gone` once the customer disconnected it: the agent
    removes its own files. Throttled `connect-agent` 60/min.

    Args:
        body (ReportConnectedServerBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ConnectRefusal | Error | ReportConnectedServerResponse200]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: ReportConnectedServerBody,
) -> ConnectRefusal | Error | ReportConnectedServerResponse200 | None:
    """A connected machine's 5-minute report (machine-to-engine).

     `Authorization: Bearer <agent token>`. `managed` is false while management is paused for non-payment
    (the machine itself is never touched). `410 gone` once the customer disconnected it: the agent
    removes its own files. Throttled `connect-agent` 60/min.

    Args:
        body (ReportConnectedServerBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ConnectRefusal | Error | ReportConnectedServerResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
