from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_hostile_case_envelope import AdminHostileCaseEnvelope
from ...models.admin_hostile_case_note import AdminHostileCaseNote
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    case_id: UUID,
    *,
    body: AdminHostileCaseNote | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/hostile-accounts/{case_id}/contain".format(
            case_id=quote(str(case_id), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminHostileCaseEnvelope | Error | None:
    if response.status_code == 200:
        response_200 = AdminHostileCaseEnvelope.from_dict(response.json())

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


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AdminHostileCaseEnvelope | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    case_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdminHostileCaseNote | Unset = UNSET,
) -> Response[AdminHostileCaseEnvelope | Error]:
    """Contain a flagged account (staff, audit-logged).

     Bans the account (suspends it and ends its sessions), revokes its API keys, suspends its active
    sites and blocks the IPs its signals came from, recording every id so release can put exactly those
    back. A person may contain a paying account on purpose; the sweep never does. `422` for a fenced
    account, a closed case or one already contained. Requires `abuse.manage`.

    Args:
        case_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdminHostileCaseNote | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminHostileCaseEnvelope | Error]
    """

    kwargs = _get_kwargs(
        case_id=case_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    case_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdminHostileCaseNote | Unset = UNSET,
) -> AdminHostileCaseEnvelope | Error | None:
    """Contain a flagged account (staff, audit-logged).

     Bans the account (suspends it and ends its sessions), revokes its API keys, suspends its active
    sites and blocks the IPs its signals came from, recording every id so release can put exactly those
    back. A person may contain a paying account on purpose; the sweep never does. `422` for a fenced
    account, a closed case or one already contained. Requires `abuse.manage`.

    Args:
        case_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdminHostileCaseNote | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminHostileCaseEnvelope | Error
    """

    return sync_detailed(
        case_id=case_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    case_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdminHostileCaseNote | Unset = UNSET,
) -> Response[AdminHostileCaseEnvelope | Error]:
    """Contain a flagged account (staff, audit-logged).

     Bans the account (suspends it and ends its sessions), revokes its API keys, suspends its active
    sites and blocks the IPs its signals came from, recording every id so release can put exactly those
    back. A person may contain a paying account on purpose; the sweep never does. `422` for a fenced
    account, a closed case or one already contained. Requires `abuse.manage`.

    Args:
        case_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdminHostileCaseNote | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminHostileCaseEnvelope | Error]
    """

    kwargs = _get_kwargs(
        case_id=case_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    case_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdminHostileCaseNote | Unset = UNSET,
) -> AdminHostileCaseEnvelope | Error | None:
    """Contain a flagged account (staff, audit-logged).

     Bans the account (suspends it and ends its sessions), revokes its API keys, suspends its active
    sites and blocks the IPs its signals came from, recording every id so release can put exactly those
    back. A person may contain a paying account on purpose; the sweep never does. `422` for a fenced
    account, a closed case or one already contained. Requires `abuse.manage`.

    Args:
        case_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdminHostileCaseNote | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminHostileCaseEnvelope | Error
    """

    return (
        await asyncio_detailed(
            case_id=case_id,
            client=client,
            body=body,
        )
    ).parsed
