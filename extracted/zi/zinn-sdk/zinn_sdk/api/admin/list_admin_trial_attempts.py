from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_trial_attempt_list import AdminTrialAttemptList
from ...models.error import Error
from ...models.list_admin_trial_attempts_allowed import ListAdminTrialAttemptsAllowed
from ...models.list_admin_trial_attempts_decision import ListAdminTrialAttemptsDecision
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    decision: ListAdminTrialAttemptsDecision | Unset = UNSET,
    allowed: ListAdminTrialAttemptsAllowed | Unset = ListAdminTrialAttemptsAllowed.ALL,
    org_id: UUID | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_decision: str | Unset = UNSET
    if not isinstance(decision, Unset):
        json_decision = decision.value

    params["decision"] = json_decision

    json_allowed: str | Unset = UNSET
    if not isinstance(allowed, Unset):
        json_allowed = allowed.value

    params["allowed"] = json_allowed

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params["cursor"] = cursor

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/trial-guard/attempts",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminTrialAttemptList | Error | None:
    if response.status_code == 200:
        response_200 = AdminTrialAttemptList.from_dict(response.json())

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
) -> Response[AdminTrialAttemptList | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    decision: ListAdminTrialAttemptsDecision | Unset = UNSET,
    allowed: ListAdminTrialAttemptsAllowed | Unset = ListAdminTrialAttemptsAllowed.ALL,
    org_id: UUID | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[AdminTrialAttemptList | Error]:
    """Free trials the guard blocked or flagged, newest first.

     Each row names the RULES that matched and the ACCOUNTS they matched against — never an identifier
    (no email, IP, name or hash leaves the engine). A repeat by the same account within 24 hours updates
    the same row (`repeats`). Requires `abuse.view`.

    Args:
        decision (ListAdminTrialAttemptsDecision | Unset):
        allowed (ListAdminTrialAttemptsAllowed | Unset):  Default:
            ListAdminTrialAttemptsAllowed.ALL.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminTrialAttemptList | Error]
    """

    kwargs = _get_kwargs(
        decision=decision,
        allowed=allowed,
        org_id=org_id,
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
    decision: ListAdminTrialAttemptsDecision | Unset = UNSET,
    allowed: ListAdminTrialAttemptsAllowed | Unset = ListAdminTrialAttemptsAllowed.ALL,
    org_id: UUID | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> AdminTrialAttemptList | Error | None:
    """Free trials the guard blocked or flagged, newest first.

     Each row names the RULES that matched and the ACCOUNTS they matched against — never an identifier
    (no email, IP, name or hash leaves the engine). A repeat by the same account within 24 hours updates
    the same row (`repeats`). Requires `abuse.view`.

    Args:
        decision (ListAdminTrialAttemptsDecision | Unset):
        allowed (ListAdminTrialAttemptsAllowed | Unset):  Default:
            ListAdminTrialAttemptsAllowed.ALL.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminTrialAttemptList | Error
    """

    return sync_detailed(
        client=client,
        decision=decision,
        allowed=allowed,
        org_id=org_id,
        cursor=cursor,
        limit=limit,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    decision: ListAdminTrialAttemptsDecision | Unset = UNSET,
    allowed: ListAdminTrialAttemptsAllowed | Unset = ListAdminTrialAttemptsAllowed.ALL,
    org_id: UUID | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[AdminTrialAttemptList | Error]:
    """Free trials the guard blocked or flagged, newest first.

     Each row names the RULES that matched and the ACCOUNTS they matched against — never an identifier
    (no email, IP, name or hash leaves the engine). A repeat by the same account within 24 hours updates
    the same row (`repeats`). Requires `abuse.view`.

    Args:
        decision (ListAdminTrialAttemptsDecision | Unset):
        allowed (ListAdminTrialAttemptsAllowed | Unset):  Default:
            ListAdminTrialAttemptsAllowed.ALL.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminTrialAttemptList | Error]
    """

    kwargs = _get_kwargs(
        decision=decision,
        allowed=allowed,
        org_id=org_id,
        cursor=cursor,
        limit=limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    decision: ListAdminTrialAttemptsDecision | Unset = UNSET,
    allowed: ListAdminTrialAttemptsAllowed | Unset = ListAdminTrialAttemptsAllowed.ALL,
    org_id: UUID | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> AdminTrialAttemptList | Error | None:
    """Free trials the guard blocked or flagged, newest first.

     Each row names the RULES that matched and the ACCOUNTS they matched against — never an identifier
    (no email, IP, name or hash leaves the engine). A repeat by the same account within 24 hours updates
    the same row (`repeats`). Requires `abuse.view`.

    Args:
        decision (ListAdminTrialAttemptsDecision | Unset):
        allowed (ListAdminTrialAttemptsAllowed | Unset):  Default:
            ListAdminTrialAttemptsAllowed.ALL.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminTrialAttemptList | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            decision=decision,
            allowed=allowed,
            org_id=org_id,
            cursor=cursor,
            limit=limit,
        )
    ).parsed
