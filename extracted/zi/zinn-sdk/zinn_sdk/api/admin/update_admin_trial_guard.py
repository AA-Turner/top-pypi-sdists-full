from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_trial_guard_envelope import AdminTrialGuardEnvelope
from ...models.admin_trial_guard_update import AdminTrialGuardUpdate
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: AdminTrialGuardUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/admin/trial-guard",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminTrialGuardEnvelope | Error | None:
    if response.status_code == 200:
        response_200 = AdminTrialGuardEnvelope.from_dict(response.json())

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
) -> Response[AdminTrialGuardEnvelope | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AdminTrialGuardUpdate,
) -> Response[AdminTrialGuardEnvelope | Error]:
    """Switch the free-trial protection on or off, or set the proof accounts.

     Switched OFF every trial is allowed again, including a second one for the same person; the history
    keeps being recorded, so switching it back on blocks them again at once. Proof accounts are our own
    (internal) accounts treated as ordinary customers, for a live drill. Every change is an audit row
    (`trialguard.switch`). Requires `abuse.manage`.

    Args:
        body (AdminTrialGuardUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminTrialGuardEnvelope | Error]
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
    client: AuthenticatedClient | Client,
    body: AdminTrialGuardUpdate,
) -> AdminTrialGuardEnvelope | Error | None:
    """Switch the free-trial protection on or off, or set the proof accounts.

     Switched OFF every trial is allowed again, including a second one for the same person; the history
    keeps being recorded, so switching it back on blocks them again at once. Proof accounts are our own
    (internal) accounts treated as ordinary customers, for a live drill. Every change is an audit row
    (`trialguard.switch`). Requires `abuse.manage`.

    Args:
        body (AdminTrialGuardUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminTrialGuardEnvelope | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AdminTrialGuardUpdate,
) -> Response[AdminTrialGuardEnvelope | Error]:
    """Switch the free-trial protection on or off, or set the proof accounts.

     Switched OFF every trial is allowed again, including a second one for the same person; the history
    keeps being recorded, so switching it back on blocks them again at once. Proof accounts are our own
    (internal) accounts treated as ordinary customers, for a live drill. Every change is an audit row
    (`trialguard.switch`). Requires `abuse.manage`.

    Args:
        body (AdminTrialGuardUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminTrialGuardEnvelope | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: AdminTrialGuardUpdate,
) -> AdminTrialGuardEnvelope | Error | None:
    """Switch the free-trial protection on or off, or set the proof accounts.

     Switched OFF every trial is allowed again, including a second one for the same person; the history
    keeps being recorded, so switching it back on blocks them again at once. Proof accounts are our own
    (internal) accounts treated as ordinary customers, for a live drill. Every change is an audit row
    (`trialguard.switch`). Requires `abuse.manage`.

    Args:
        body (AdminTrialGuardUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminTrialGuardEnvelope | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
