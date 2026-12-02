from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.box_incident import BoxIncident
from ...models.close_box_incident_body import CloseBoxIncidentBody
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    incident_id: UUID,
    *,
    body: CloseBoxIncidentBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/selfheal/incidents/{incident_id}/close".format(
            incident_id=quote(str(incident_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> BoxIncident | Error | None:
    if response.status_code == 200:
        response_200 = BoxIncident.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[BoxIncident | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    incident_id: UUID,
    *,
    client: AuthenticatedClient,
    body: CloseBoxIncidentBody,
) -> Response[BoxIncident | Error]:
    """Close a box incident by hand, which stops its ladder.

     **Staff only** (`fleet.manage`). For an outage staff are handling themselves; the recovery workflow
    sees the closed state at its next check and stops. A `note` is required and goes on the timeline.

    Args:
        incident_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CloseBoxIncidentBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BoxIncident | Error]
    """

    kwargs = _get_kwargs(
        incident_id=incident_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    incident_id: UUID,
    *,
    client: AuthenticatedClient,
    body: CloseBoxIncidentBody,
) -> BoxIncident | Error | None:
    """Close a box incident by hand, which stops its ladder.

     **Staff only** (`fleet.manage`). For an outage staff are handling themselves; the recovery workflow
    sees the closed state at its next check and stops. A `note` is required and goes on the timeline.

    Args:
        incident_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CloseBoxIncidentBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BoxIncident | Error
    """

    return sync_detailed(
        incident_id=incident_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    incident_id: UUID,
    *,
    client: AuthenticatedClient,
    body: CloseBoxIncidentBody,
) -> Response[BoxIncident | Error]:
    """Close a box incident by hand, which stops its ladder.

     **Staff only** (`fleet.manage`). For an outage staff are handling themselves; the recovery workflow
    sees the closed state at its next check and stops. A `note` is required and goes on the timeline.

    Args:
        incident_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CloseBoxIncidentBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BoxIncident | Error]
    """

    kwargs = _get_kwargs(
        incident_id=incident_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    incident_id: UUID,
    *,
    client: AuthenticatedClient,
    body: CloseBoxIncidentBody,
) -> BoxIncident | Error | None:
    """Close a box incident by hand, which stops its ladder.

     **Staff only** (`fleet.manage`). For an outage staff are handling themselves; the recovery workflow
    sees the closed state at its next check and stops. A `note` is required and goes on the timeline.

    Args:
        incident_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CloseBoxIncidentBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BoxIncident | Error
    """

    return (
        await asyncio_detailed(
            incident_id=incident_id,
            client=client,
            body=body,
        )
    ).parsed
