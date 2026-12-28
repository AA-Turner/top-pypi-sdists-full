from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.trial import Trial
from ...models.trial_winback_take import TrialWinbackTake
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: TrialWinbackTake | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/trials/winback",
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | Trial | None:
    if response.status_code == 200:
        response_200 = Trial.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | Trial]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: TrialWinbackTake | Unset = UNSET,
) -> Response[Error | Trial]:
    """Take the one-time 7-day extension — the ended trial runs again for 7 days.

     The SAME trial row runs again until now + 7 days: same product line, same site limit, same plan;
    nothing is upgraded and nothing is charged. Sites the trial's end took offline come back, unless
    another enforcement (malware, abuse) holds them. Only a signed-in person may take it — not an API
    key and not a staff impersonation session (`refusal.trial.winback.personOnly`). Refusals:
    `refusal.trial.winback.alreadyUsed` (this person or this account already took it),
    `refusal.trial.winback.notOffered`. Audit-logged as `trial.winback_extended`. It spends a one-time
    offer, so it requires `billing.payment.manage` on the account; `billing.view` alone is refused with
    403.

    Args:
        body (TrialWinbackTake | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | Trial]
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
    body: TrialWinbackTake | Unset = UNSET,
) -> Error | Trial | None:
    """Take the one-time 7-day extension — the ended trial runs again for 7 days.

     The SAME trial row runs again until now + 7 days: same product line, same site limit, same plan;
    nothing is upgraded and nothing is charged. Sites the trial's end took offline come back, unless
    another enforcement (malware, abuse) holds them. Only a signed-in person may take it — not an API
    key and not a staff impersonation session (`refusal.trial.winback.personOnly`). Refusals:
    `refusal.trial.winback.alreadyUsed` (this person or this account already took it),
    `refusal.trial.winback.notOffered`. Audit-logged as `trial.winback_extended`. It spends a one-time
    offer, so it requires `billing.payment.manage` on the account; `billing.view` alone is refused with
    403.

    Args:
        body (TrialWinbackTake | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | Trial
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: TrialWinbackTake | Unset = UNSET,
) -> Response[Error | Trial]:
    """Take the one-time 7-day extension — the ended trial runs again for 7 days.

     The SAME trial row runs again until now + 7 days: same product line, same site limit, same plan;
    nothing is upgraded and nothing is charged. Sites the trial's end took offline come back, unless
    another enforcement (malware, abuse) holds them. Only a signed-in person may take it — not an API
    key and not a staff impersonation session (`refusal.trial.winback.personOnly`). Refusals:
    `refusal.trial.winback.alreadyUsed` (this person or this account already took it),
    `refusal.trial.winback.notOffered`. Audit-logged as `trial.winback_extended`. It spends a one-time
    offer, so it requires `billing.payment.manage` on the account; `billing.view` alone is refused with
    403.

    Args:
        body (TrialWinbackTake | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | Trial]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: TrialWinbackTake | Unset = UNSET,
) -> Error | Trial | None:
    """Take the one-time 7-day extension — the ended trial runs again for 7 days.

     The SAME trial row runs again until now + 7 days: same product line, same site limit, same plan;
    nothing is upgraded and nothing is charged. Sites the trial's end took offline come back, unless
    another enforcement (malware, abuse) holds them. Only a signed-in person may take it — not an API
    key and not a staff impersonation session (`refusal.trial.winback.personOnly`). Refusals:
    `refusal.trial.winback.alreadyUsed` (this person or this account already took it),
    `refusal.trial.winback.notOffered`. Audit-logged as `trial.winback_extended`. It spends a one-time
    offer, so it requires `billing.payment.manage` on the account; `billing.view` alone is refused with
    403.

    Args:
        body (TrialWinbackTake | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | Trial
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
