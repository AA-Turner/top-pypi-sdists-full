from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_abuse_match_list import AdminAbuseMatchList
from ...models.error import Error
from ...models.list_admin_abuse_matches_outcome import ListAdminAbuseMatchesOutcome
from ...models.list_admin_abuse_matches_reviewed import ListAdminAbuseMatchesReviewed
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    outcome: ListAdminAbuseMatchesOutcome | Unset = UNSET,
    reviewed: ListAdminAbuseMatchesReviewed | Unset = ListAdminAbuseMatchesReviewed.ALL,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_outcome: str | Unset = UNSET
    if not isinstance(outcome, Unset):
        json_outcome = outcome.value

    params["outcome"] = json_outcome

    json_reviewed: str | Unset = UNSET
    if not isinstance(reviewed, Unset):
        json_reviewed = reviewed.value

    params["reviewed"] = json_reviewed

    params["cursor"] = cursor

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/abuse-bans/matches",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminAbuseMatchList | Error | None:
    if response.status_code == 200:
        response_200 = AdminAbuseMatchList.from_dict(response.json())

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
) -> Response[AdminAbuseMatchList | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    outcome: ListAdminAbuseMatchesOutcome | Unset = UNSET,
    reviewed: ListAdminAbuseMatchesReviewed | Unset = ListAdminAbuseMatchesReviewed.ALL,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[AdminAbuseMatchList | Error]:
    """What matched an active ban - refused, locked or flagged - newest first (staff).

     `org_id` is null for a guest checkout refused before an account existed. A repeat of the same match
    within a day updates the same row (`repeats`). Requires `abuse.view`.

    Args:
        outcome (ListAdminAbuseMatchesOutcome | Unset):
        reviewed (ListAdminAbuseMatchesReviewed | Unset):  Default:
            ListAdminAbuseMatchesReviewed.ALL.
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminAbuseMatchList | Error]
    """

    kwargs = _get_kwargs(
        outcome=outcome,
        reviewed=reviewed,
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
    outcome: ListAdminAbuseMatchesOutcome | Unset = UNSET,
    reviewed: ListAdminAbuseMatchesReviewed | Unset = ListAdminAbuseMatchesReviewed.ALL,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> AdminAbuseMatchList | Error | None:
    """What matched an active ban - refused, locked or flagged - newest first (staff).

     `org_id` is null for a guest checkout refused before an account existed. A repeat of the same match
    within a day updates the same row (`repeats`). Requires `abuse.view`.

    Args:
        outcome (ListAdminAbuseMatchesOutcome | Unset):
        reviewed (ListAdminAbuseMatchesReviewed | Unset):  Default:
            ListAdminAbuseMatchesReviewed.ALL.
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminAbuseMatchList | Error
    """

    return sync_detailed(
        client=client,
        outcome=outcome,
        reviewed=reviewed,
        cursor=cursor,
        limit=limit,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    outcome: ListAdminAbuseMatchesOutcome | Unset = UNSET,
    reviewed: ListAdminAbuseMatchesReviewed | Unset = ListAdminAbuseMatchesReviewed.ALL,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[AdminAbuseMatchList | Error]:
    """What matched an active ban - refused, locked or flagged - newest first (staff).

     `org_id` is null for a guest checkout refused before an account existed. A repeat of the same match
    within a day updates the same row (`repeats`). Requires `abuse.view`.

    Args:
        outcome (ListAdminAbuseMatchesOutcome | Unset):
        reviewed (ListAdminAbuseMatchesReviewed | Unset):  Default:
            ListAdminAbuseMatchesReviewed.ALL.
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminAbuseMatchList | Error]
    """

    kwargs = _get_kwargs(
        outcome=outcome,
        reviewed=reviewed,
        cursor=cursor,
        limit=limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    outcome: ListAdminAbuseMatchesOutcome | Unset = UNSET,
    reviewed: ListAdminAbuseMatchesReviewed | Unset = ListAdminAbuseMatchesReviewed.ALL,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> AdminAbuseMatchList | Error | None:
    """What matched an active ban - refused, locked or flagged - newest first (staff).

     `org_id` is null for a guest checkout refused before an account existed. A repeat of the same match
    within a day updates the same row (`repeats`). Requires `abuse.view`.

    Args:
        outcome (ListAdminAbuseMatchesOutcome | Unset):
        reviewed (ListAdminAbuseMatchesReviewed | Unset):  Default:
            ListAdminAbuseMatchesReviewed.ALL.
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminAbuseMatchList | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            outcome=outcome,
            reviewed=reviewed,
            cursor=cursor,
            limit=limit,
        )
    ).parsed
