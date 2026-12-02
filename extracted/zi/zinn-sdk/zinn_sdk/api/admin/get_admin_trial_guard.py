from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_trial_guard_envelope import AdminTrialGuardEnvelope
from ...models.error import Error
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/trial-guard",
    }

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
) -> Response[AdminTrialGuardEnvelope | Error]:
    """The free-trial abuse guard — switch, counts and rules.

     docs/1000 §1. One free trial per person or company, not per account. Returns the emergency switch,
    the proof (test) accounts, where the hashing key comes from (`vault` or `derived` — a derived key
    starts a history the configured key will not match), last-7-day counts and the rules with whether
    each blocks or only flags. Requires the staff key `abuse.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminTrialGuardEnvelope | Error]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> AdminTrialGuardEnvelope | Error | None:
    """The free-trial abuse guard — switch, counts and rules.

     docs/1000 §1. One free trial per person or company, not per account. Returns the emergency switch,
    the proof (test) accounts, where the hashing key comes from (`vault` or `derived` — a derived key
    starts a history the configured key will not match), last-7-day counts and the rules with whether
    each blocks or only flags. Requires the staff key `abuse.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminTrialGuardEnvelope | Error
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdminTrialGuardEnvelope | Error]:
    """The free-trial abuse guard — switch, counts and rules.

     docs/1000 §1. One free trial per person or company, not per account. Returns the emergency switch,
    the proof (test) accounts, where the hashing key comes from (`vault` or `derived` — a derived key
    starts a history the configured key will not match), last-7-day counts and the rules with whether
    each blocks or only flags. Requires the staff key `abuse.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminTrialGuardEnvelope | Error]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> AdminTrialGuardEnvelope | Error | None:
    """The free-trial abuse guard — switch, counts and rules.

     docs/1000 §1. One free trial per person or company, not per account. Returns the emergency switch,
    the proof (test) accounts, where the hashing key comes from (`vault` or `derived` — a derived key
    starts a history the configured key will not match), last-7-day counts and the rules with whether
    each blocks or only flags. Requires the staff key `abuse.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminTrialGuardEnvelope | Error
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
