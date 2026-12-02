from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.self_heal_policy import SelfHealPolicy
from ...models.self_heal_policy_update import SelfHealPolicyUpdate
from ...types import Response


def _get_kwargs(
    *,
    body: SelfHealPolicyUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/admin/selfheal/policy",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SelfHealPolicy | None:
    if response.status_code == 200:
        response_200 = SelfHealPolicy.from_dict(response.json())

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
) -> Response[Error | SelfHealPolicy]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
    body: SelfHealPolicyUpdate,
) -> Response[Error | SelfHealPolicy]:
    """Change the self-healers' switches and limits (partial update).

     **Staff only** (`fleet.manage`), audit-logged with every changed field's before and after. Switching
    a healer off (or to dry-run) stops it ACTING at its next step; it never stops detection or alerts.
    Every bound is enforced here so a typo cannot disable a guard (for example at least 2 down
    observations over at least 120 s).

    Args:
        body (SelfHealPolicyUpdate): A partial update — send only the fields to change.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SelfHealPolicy]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient,
    body: SelfHealPolicyUpdate,
) -> Error | SelfHealPolicy | None:
    """Change the self-healers' switches and limits (partial update).

     **Staff only** (`fleet.manage`), audit-logged with every changed field's before and after. Switching
    a healer off (or to dry-run) stops it ACTING at its next step; it never stops detection or alerts.
    Every bound is enforced here so a typo cannot disable a guard (for example at least 2 down
    observations over at least 120 s).

    Args:
        body (SelfHealPolicyUpdate): A partial update — send only the fields to change.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SelfHealPolicy
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    body: SelfHealPolicyUpdate,
) -> Response[Error | SelfHealPolicy]:
    """Change the self-healers' switches and limits (partial update).

     **Staff only** (`fleet.manage`), audit-logged with every changed field's before and after. Switching
    a healer off (or to dry-run) stops it ACTING at its next step; it never stops detection or alerts.
    Every bound is enforced here so a typo cannot disable a guard (for example at least 2 down
    observations over at least 120 s).

    Args:
        body (SelfHealPolicyUpdate): A partial update — send only the fields to change.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SelfHealPolicy]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient,
    body: SelfHealPolicyUpdate,
) -> Error | SelfHealPolicy | None:
    """Change the self-healers' switches and limits (partial update).

     **Staff only** (`fleet.manage`), audit-logged with every changed field's before and after. Switching
    a healer off (or to dry-run) stops it ACTING at its next step; it never stops detection or alerts.
    Every bound is enforced here so a typo cannot disable a guard (for example at least 2 down
    observations over at least 120 s).

    Args:
        body (SelfHealPolicyUpdate): A partial update — send only the fields to change.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SelfHealPolicy
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
