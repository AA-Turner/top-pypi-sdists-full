from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.send_connector_diagnostics_body import SendConnectorDiagnosticsBody
from ...models.send_connector_diagnostics_response_200 import SendConnectorDiagnosticsResponse200
from ...models.send_connector_diagnostics_response_413 import SendConnectorDiagnosticsResponse413
from ...types import Response


def _get_kwargs(
    *,
    body: SendConnectorDiagnosticsBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/connector/diagnostics",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SendConnectorDiagnosticsResponse200 | SendConnectorDiagnosticsResponse413 | None:
    if response.status_code == 200:
        response_200 = SendConnectorDiagnosticsResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 413:
        response_413 = SendConnectorDiagnosticsResponse413.from_dict(response.json())

        return response_413

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SendConnectorDiagnosticsResponse200 | SendConnectorDiagnosticsResponse413]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SendConnectorDiagnosticsBody,
) -> Response[Error | SendConnectorDiagnosticsResponse200 | SendConnectorDiagnosticsResponse413]:
    """A support report a site owner chose to send — called by any Zinn® WordPress plugin.

     ⚖️ Owner ruling 2026-09-08, asked directly: the plugin shows the customer **exactly what will be
    sent, redacted, before they press send**. Declared secrets are omitted from the payload entirely
    rather than blanked, and the preview is the same bytes as the request body.

    ⛔ **Unauthenticated by design.** The customer most in need of sending a report is the one whose
    credential has just been revoked, so requiring the token would refuse exactly the population the
    feature exists for. A token, when present, ATTRIBUTES the report to an org and opens a real support
    ticket on that org's queue; without one the report is logged against the returned reference for an
    agent to find.

    The report is stored and never executed, never rendered as markup and never used to look anything up
    — it is written by PHP on a server we do not control.

    Args:
        body (SendConnectorDiagnosticsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SendConnectorDiagnosticsResponse200 | SendConnectorDiagnosticsResponse413]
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
    body: SendConnectorDiagnosticsBody,
) -> Error | SendConnectorDiagnosticsResponse200 | SendConnectorDiagnosticsResponse413 | None:
    """A support report a site owner chose to send — called by any Zinn® WordPress plugin.

     ⚖️ Owner ruling 2026-09-08, asked directly: the plugin shows the customer **exactly what will be
    sent, redacted, before they press send**. Declared secrets are omitted from the payload entirely
    rather than blanked, and the preview is the same bytes as the request body.

    ⛔ **Unauthenticated by design.** The customer most in need of sending a report is the one whose
    credential has just been revoked, so requiring the token would refuse exactly the population the
    feature exists for. A token, when present, ATTRIBUTES the report to an org and opens a real support
    ticket on that org's queue; without one the report is logged against the returned reference for an
    agent to find.

    The report is stored and never executed, never rendered as markup and never used to look anything up
    — it is written by PHP on a server we do not control.

    Args:
        body (SendConnectorDiagnosticsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SendConnectorDiagnosticsResponse200 | SendConnectorDiagnosticsResponse413
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SendConnectorDiagnosticsBody,
) -> Response[Error | SendConnectorDiagnosticsResponse200 | SendConnectorDiagnosticsResponse413]:
    """A support report a site owner chose to send — called by any Zinn® WordPress plugin.

     ⚖️ Owner ruling 2026-09-08, asked directly: the plugin shows the customer **exactly what will be
    sent, redacted, before they press send**. Declared secrets are omitted from the payload entirely
    rather than blanked, and the preview is the same bytes as the request body.

    ⛔ **Unauthenticated by design.** The customer most in need of sending a report is the one whose
    credential has just been revoked, so requiring the token would refuse exactly the population the
    feature exists for. A token, when present, ATTRIBUTES the report to an org and opens a real support
    ticket on that org's queue; without one the report is logged against the returned reference for an
    agent to find.

    The report is stored and never executed, never rendered as markup and never used to look anything up
    — it is written by PHP on a server we do not control.

    Args:
        body (SendConnectorDiagnosticsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SendConnectorDiagnosticsResponse200 | SendConnectorDiagnosticsResponse413]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: SendConnectorDiagnosticsBody,
) -> Error | SendConnectorDiagnosticsResponse200 | SendConnectorDiagnosticsResponse413 | None:
    """A support report a site owner chose to send — called by any Zinn® WordPress plugin.

     ⚖️ Owner ruling 2026-09-08, asked directly: the plugin shows the customer **exactly what will be
    sent, redacted, before they press send**. Declared secrets are omitted from the payload entirely
    rather than blanked, and the preview is the same bytes as the request body.

    ⛔ **Unauthenticated by design.** The customer most in need of sending a report is the one whose
    credential has just been revoked, so requiring the token would refuse exactly the population the
    feature exists for. A token, when present, ATTRIBUTES the report to an org and opens a real support
    ticket on that org's queue; without one the report is logged against the returned reference for an
    agent to find.

    The report is stored and never executed, never rendered as markup and never used to look anything up
    — it is written by PHP on a server we do not control.

    Args:
        body (SendConnectorDiagnosticsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SendConnectorDiagnosticsResponse200 | SendConnectorDiagnosticsResponse413
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
