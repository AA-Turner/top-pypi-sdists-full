from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.incident_kind import IncidentKind
from ...models.list_incidents_response_200 import ListIncidentsResponse200
from ...models.list_incidents_state import ListIncidentsState
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    state: ListIncidentsState | Unset = ListIncidentsState.ACTIVE,
    kind: IncidentKind | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_state: str | Unset = UNSET
    if not isinstance(state, Unset):
        json_state = state.value

    params["state"] = json_state

    json_kind: str | Unset = UNSET
    if not isinstance(kind, Unset):
        json_kind = kind.value

    params["kind"] = json_kind

    params["cursor"] = cursor

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/incidents",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListIncidentsResponse200 | None:
    if response.status_code == 200:
        response_200 = ListIncidentsResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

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
) -> Response[Error | ListIncidentsResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    state: ListIncidentsState | Unset = ListIncidentsState.ACTIVE,
    kind: IncidentKind | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[Error | ListIncidentsResponse200]:
    """The incident register the AI responder works (staff).

     One row per live problem from any detector (Alertmanager rules, the liveness watch, the CDN
    suspension sweep, the site heal ladder), owned by the AI responder until it is gone (INCIDENT-AI,
    owner 2026-11-30). Incidents still being worked (`open`, `acting`, `paged`) by default;
    `state=resolved`, `state=all` or one exact state for the rest, `kind` for one kind of problem.
    Newest first. Read-only: an incident resolves when its detector stops reporting it. Requires staff +
    `ops.deploys.read`.

    Args:
        state (ListIncidentsState | Unset):  Default: ListIncidentsState.ACTIVE.
        kind (IncidentKind | Unset): What kind of problem an incident is; the responder's playbook
            key.
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListIncidentsResponse200]
    """

    kwargs = _get_kwargs(
        state=state,
        kind=kind,
        cursor=cursor,
        limit=limit,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    state: ListIncidentsState | Unset = ListIncidentsState.ACTIVE,
    kind: IncidentKind | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Error | ListIncidentsResponse200 | None:
    """The incident register the AI responder works (staff).

     One row per live problem from any detector (Alertmanager rules, the liveness watch, the CDN
    suspension sweep, the site heal ladder), owned by the AI responder until it is gone (INCIDENT-AI,
    owner 2026-11-30). Incidents still being worked (`open`, `acting`, `paged`) by default;
    `state=resolved`, `state=all` or one exact state for the rest, `kind` for one kind of problem.
    Newest first. Read-only: an incident resolves when its detector stops reporting it. Requires staff +
    `ops.deploys.read`.

    Args:
        state (ListIncidentsState | Unset):  Default: ListIncidentsState.ACTIVE.
        kind (IncidentKind | Unset): What kind of problem an incident is; the responder's playbook
            key.
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListIncidentsResponse200
    """

    return sync_detailed(
        client=client,
        state=state,
        kind=kind,
        cursor=cursor,
        limit=limit,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    state: ListIncidentsState | Unset = ListIncidentsState.ACTIVE,
    kind: IncidentKind | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[Error | ListIncidentsResponse200]:
    """The incident register the AI responder works (staff).

     One row per live problem from any detector (Alertmanager rules, the liveness watch, the CDN
    suspension sweep, the site heal ladder), owned by the AI responder until it is gone (INCIDENT-AI,
    owner 2026-11-30). Incidents still being worked (`open`, `acting`, `paged`) by default;
    `state=resolved`, `state=all` or one exact state for the rest, `kind` for one kind of problem.
    Newest first. Read-only: an incident resolves when its detector stops reporting it. Requires staff +
    `ops.deploys.read`.

    Args:
        state (ListIncidentsState | Unset):  Default: ListIncidentsState.ACTIVE.
        kind (IncidentKind | Unset): What kind of problem an incident is; the responder's playbook
            key.
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListIncidentsResponse200]
    """

    kwargs = _get_kwargs(
        state=state,
        kind=kind,
        cursor=cursor,
        limit=limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    state: ListIncidentsState | Unset = ListIncidentsState.ACTIVE,
    kind: IncidentKind | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Error | ListIncidentsResponse200 | None:
    """The incident register the AI responder works (staff).

     One row per live problem from any detector (Alertmanager rules, the liveness watch, the CDN
    suspension sweep, the site heal ladder), owned by the AI responder until it is gone (INCIDENT-AI,
    owner 2026-11-30). Incidents still being worked (`open`, `acting`, `paged`) by default;
    `state=resolved`, `state=all` or one exact state for the rest, `kind` for one kind of problem.
    Newest first. Read-only: an incident resolves when its detector stops reporting it. Requires staff +
    `ops.deploys.read`.

    Args:
        state (ListIncidentsState | Unset):  Default: ListIncidentsState.ACTIVE.
        kind (IncidentKind | Unset): What kind of problem an incident is; the responder's playbook
            key.
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListIncidentsResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            state=state,
            kind=kind,
            cursor=cursor,
            limit=limit,
        )
    ).parsed
