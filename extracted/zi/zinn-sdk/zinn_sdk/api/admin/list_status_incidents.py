from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.status_incident_list import StatusIncidentList
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/status/incidents",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | StatusIncidentList | None:
    if response.status_code == 200:
        response_200 = StatusIncidentList.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | StatusIncidentList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | StatusIncidentList]:
    """Every public status incident (staff).

     docs/121. Includes the staff-only fields (`internal_note`, `created_by`) that the public projection
    deliberately omits, and `published_at` — which is **null** when an incident exists for us and the
    public cannot see it.

    `publisher` names the resolved status-page driver; `in_memory` means incidents are being stored and
    published nowhere.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StatusIncidentList]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | StatusIncidentList | None:
    """Every public status incident (staff).

     docs/121. Includes the staff-only fields (`internal_note`, `created_by`) that the public projection
    deliberately omits, and `published_at` — which is **null** when an incident exists for us and the
    public cannot see it.

    `publisher` names the resolved status-page driver; `in_memory` means incidents are being stored and
    published nowhere.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StatusIncidentList
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | StatusIncidentList]:
    """Every public status incident (staff).

     docs/121. Includes the staff-only fields (`internal_note`, `created_by`) that the public projection
    deliberately omits, and `published_at` — which is **null** when an incident exists for us and the
    public cannot see it.

    `publisher` names the resolved status-page driver; `in_memory` means incidents are being stored and
    published nowhere.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StatusIncidentList]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | StatusIncidentList | None:
    """Every public status incident (staff).

     docs/121. Includes the staff-only fields (`internal_note`, `created_by`) that the public projection
    deliberately omits, and `published_at` — which is **null** when an incident exists for us and the
    public cannot see it.

    `publisher` names the resolved status-page driver; `in_memory` means incidents are being stored and
    published nowhere.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StatusIncidentList
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
