from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_support_spam_guard_action import GetSupportSpamGuardAction
from ...models.support_spam_guard import SupportSpamGuard
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    action: GetSupportSpamGuardAction | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_action: str | Unset = UNSET
    if not isinstance(action, Unset):
        json_action = action.value

    params["action"] = json_action

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/support/spam-guard",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SupportSpamGuard | None:
    if response.status_code == 200:
        response_200 = SupportSpamGuard.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SupportSpamGuard]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    action: GetSupportSpamGuardAction | Unset = UNSET,
) -> Response[Error | SupportSpamGuard]:
    """What the support spam guard did, every sender block, and the limits in force.

     s1014 TICKETSPAM — V1's ticket anti-spam protections, ported. The newest decisions (`merged`,
    `held`, `refused`; V1's `LimitEvent` widened), every sender block with its history, and the limits.
    Staff only, `tickets.manage`.

    Args:
        action (GetSupportSpamGuardAction | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SupportSpamGuard]
    """

    kwargs = _get_kwargs(
        action=action,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    action: GetSupportSpamGuardAction | Unset = UNSET,
) -> Error | SupportSpamGuard | None:
    """What the support spam guard did, every sender block, and the limits in force.

     s1014 TICKETSPAM — V1's ticket anti-spam protections, ported. The newest decisions (`merged`,
    `held`, `refused`; V1's `LimitEvent` widened), every sender block with its history, and the limits.
    Staff only, `tickets.manage`.

    Args:
        action (GetSupportSpamGuardAction | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SupportSpamGuard
    """

    return sync_detailed(
        client=client,
        action=action,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    action: GetSupportSpamGuardAction | Unset = UNSET,
) -> Response[Error | SupportSpamGuard]:
    """What the support spam guard did, every sender block, and the limits in force.

     s1014 TICKETSPAM — V1's ticket anti-spam protections, ported. The newest decisions (`merged`,
    `held`, `refused`; V1's `LimitEvent` widened), every sender block with its history, and the limits.
    Staff only, `tickets.manage`.

    Args:
        action (GetSupportSpamGuardAction | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SupportSpamGuard]
    """

    kwargs = _get_kwargs(
        action=action,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    action: GetSupportSpamGuardAction | Unset = UNSET,
) -> Error | SupportSpamGuard | None:
    """What the support spam guard did, every sender block, and the limits in force.

     s1014 TICKETSPAM — V1's ticket anti-spam protections, ported. The newest decisions (`merged`,
    `held`, `refused`; V1's `LimitEvent` widened), every sender block with its history, and the limits.
    Staff only, `tickets.manage`.

    Args:
        action (GetSupportSpamGuardAction | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SupportSpamGuard
    """

    return (
        await asyncio_detailed(
            client=client,
            action=action,
        )
    ).parsed
