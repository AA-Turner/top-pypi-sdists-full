from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.status_incident import StatusIncident
from ...models.status_incident_resolve import StatusIncidentResolve
from ...types import Response


def _get_kwargs(
    slug: str,
    *,
    body: StatusIncidentResolve,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/status/incidents/{slug}/resolve".format(
            slug=quote(str(slug), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | StatusIncident | None:
    if response.status_code == 200:
        response_200 = StatusIncident.from_dict(response.json())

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
    body: StatusIncidentResolve,
) -> Response[Error | StatusIncident]:
    """Resolve a public status incident (staff).

     Closes it, so the public page shows **Resolved** and the incident moves into the archive and the
    feeds.

    ⭐ `body` is required and becomes the last line of the public record. "Resolved" with nothing under
    it is the least satisfying thing a status page can show someone who lost a morning to the incident.

    Args:
        slug (str):
        body (StatusIncidentResolve):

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
    body: StatusIncidentResolve,
) -> Error | StatusIncident | None:
    """Resolve a public status incident (staff).

     Closes it, so the public page shows **Resolved** and the incident moves into the archive and the
    feeds.

    ⭐ `body` is required and becomes the last line of the public record. "Resolved" with nothing under
    it is the least satisfying thing a status page can show someone who lost a morning to the incident.

    Args:
        slug (str):
        body (StatusIncidentResolve):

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
    body: StatusIncidentResolve,
) -> Response[Error | StatusIncident]:
    """Resolve a public status incident (staff).

     Closes it, so the public page shows **Resolved** and the incident moves into the archive and the
    feeds.

    ⭐ `body` is required and becomes the last line of the public record. "Resolved" with nothing under
    it is the least satisfying thing a status page can show someone who lost a morning to the incident.

    Args:
        slug (str):
        body (StatusIncidentResolve):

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
    body: StatusIncidentResolve,
) -> Error | StatusIncident | None:
    """Resolve a public status incident (staff).

     Closes it, so the public page shows **Resolved** and the incident moves into the archive and the
    feeds.

    ⭐ `body` is required and becomes the last line of the public record. "Resolved" with nothing under
    it is the least satisfying thing a status page can show someone who lost a morning to the incident.

    Args:
        slug (str):
        body (StatusIncidentResolve):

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
