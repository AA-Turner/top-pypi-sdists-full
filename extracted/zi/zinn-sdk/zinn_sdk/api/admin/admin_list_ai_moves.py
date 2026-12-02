from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_list_ai_moves_response_200 import AdminListAiMovesResponse200
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    stage: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["stage"] = stage

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/ai-moves",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminListAiMovesResponse200 | Error | None:
    if response.status_code == 200:
        response_200 = AdminListAiMovesResponse200.from_dict(response.json())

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
) -> Response[AdminListAiMovesResponse200 | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    stage: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Response[AdminListAiMovesResponse200 | Error]:
    """Every AI Move, for the migration team's oversight (staff).

     `stage` filters by stage, or `open` (not finished); `org_id` by account. No credential is returned
    here. Requires staff `extras.fulfil`.

    Args:
        stage (str | Unset):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminListAiMovesResponse200 | Error]
    """

    kwargs = _get_kwargs(
        stage=stage,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    stage: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> AdminListAiMovesResponse200 | Error | None:
    """Every AI Move, for the migration team's oversight (staff).

     `stage` filters by stage, or `open` (not finished); `org_id` by account. No credential is returned
    here. Requires staff `extras.fulfil`.

    Args:
        stage (str | Unset):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminListAiMovesResponse200 | Error
    """

    return sync_detailed(
        client=client,
        stage=stage,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    stage: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Response[AdminListAiMovesResponse200 | Error]:
    """Every AI Move, for the migration team's oversight (staff).

     `stage` filters by stage, or `open` (not finished); `org_id` by account. No credential is returned
    here. Requires staff `extras.fulfil`.

    Args:
        stage (str | Unset):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminListAiMovesResponse200 | Error]
    """

    kwargs = _get_kwargs(
        stage=stage,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    stage: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> AdminListAiMovesResponse200 | Error | None:
    """Every AI Move, for the migration team's oversight (staff).

     `stage` filters by stage, or `open` (not finished); `org_id` by account. No credential is returned
    here. Requires staff `extras.fulfil`.

    Args:
        stage (str | Unset):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminListAiMovesResponse200 | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            stage=stage,
            org_id=org_id,
        )
    ).parsed
