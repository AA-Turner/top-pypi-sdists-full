from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.status_incident import StatusIncident
from ...models.status_incident_update_create import StatusIncidentUpdateCreate
from ...types import Response


def _get_kwargs(
    slug: str,
    *,
    body: StatusIncidentUpdateCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/status/incidents/{slug}/updates".format(
            slug=quote(str(slug), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | StatusIncident | None:
    if response.status_code == 201:
        response_201 = StatusIncident.from_dict(response.json())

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
) -> Response[Error | StatusIncident]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    slug: str,
    *,
    client: AuthenticatedClient | Client,
    body: StatusIncidentUpdateCreate,
) -> Response[Error | StatusIncident]:
    """Post a timeline update and move the incident's state (staff).

     Appends one entry and moves the incident to `state` (`investigating` → `identified` → `monitoring` →
    `resolved`).

    ⭐ The incident's own state follows the newest update, which is what stops the two disagreeing: a
    banner reading "Investigating" above a timeline whose last line says "Monitoring" is a page nobody
    trusts again.

    Updates are append-only — correcting the record silently is what makes a status page stop being
    believed.

    Args:
        slug (str):
        body (StatusIncidentUpdateCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StatusIncident]
    """

    kwargs = _get_kwargs(
        slug=slug,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    slug: str,
    *,
    client: AuthenticatedClient | Client,
    body: StatusIncidentUpdateCreate,
) -> Error | StatusIncident | None:
    """Post a timeline update and move the incident's state (staff).

     Appends one entry and moves the incident to `state` (`investigating` → `identified` → `monitoring` →
    `resolved`).

    ⭐ The incident's own state follows the newest update, which is what stops the two disagreeing: a
    banner reading "Investigating" above a timeline whose last line says "Monitoring" is a page nobody
    trusts again.

    Updates are append-only — correcting the record silently is what makes a status page stop being
    believed.

    Args:
        slug (str):
        body (StatusIncidentUpdateCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StatusIncident
    """

    return sync_detailed(
        slug=slug,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    slug: str,
    *,
    client: AuthenticatedClient | Client,
    body: StatusIncidentUpdateCreate,
) -> Response[Error | StatusIncident]:
    """Post a timeline update and move the incident's state (staff).

     Appends one entry and moves the incident to `state` (`investigating` → `identified` → `monitoring` →
    `resolved`).

    ⭐ The incident's own state follows the newest update, which is what stops the two disagreeing: a
    banner reading "Investigating" above a timeline whose last line says "Monitoring" is a page nobody
    trusts again.

    Updates are append-only — correcting the record silently is what makes a status page stop being
    believed.

    Args:
        slug (str):
        body (StatusIncidentUpdateCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StatusIncident]
    """

    kwargs = _get_kwargs(
        slug=slug,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    slug: str,
    *,
    client: AuthenticatedClient | Client,
    body: StatusIncidentUpdateCreate,
) -> Error | StatusIncident | None:
    """Post a timeline update and move the incident's state (staff).

     Appends one entry and moves the incident to `state` (`investigating` → `identified` → `monitoring` →
    `resolved`).

    ⭐ The incident's own state follows the newest update, which is what stops the two disagreeing: a
    banner reading "Investigating" above a timeline whose last line says "Monitoring" is a page nobody
    trusts again.

    Updates are append-only — correcting the record silently is what makes a status page stop being
    believed.

    Args:
        slug (str):
        body (StatusIncidentUpdateCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StatusIncident
    """

    return (
        await asyncio_detailed(
            slug=slug,
            client=client,
            body=body,
        )
    ).parsed
