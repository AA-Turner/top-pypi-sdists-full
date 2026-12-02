from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_fleet_converge_targets_response_200 import GetFleetConvergeTargetsResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    provider_addresses: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["provider_addresses"] = provider_addresses

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/fleet/converge-targets",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GetFleetConvergeTargetsResponse200 | None:
    if response.status_code == 200:
        response_200 = GetFleetConvergeTargetsResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | GetFleetConvergeTargetsResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    provider_addresses: str | Unset = UNSET,
) -> Response[Error | GetFleetConvergeTargetsResponse200]:
    """Every box the fleet automation must keep current (staff).

     The enrolment registry for `worker-converge.yml`, served from the engine's own `Worker` table rather
    than from a cloud provider's label.

    **Why the source matters.** The converge used to pick its targets by asking Hetzner for servers
    tagged `role=hosting-worker`. Measured 2026-09-06: 48 servers in that account, one carried the tag,
    and a worker holding five live customer sites was not in the account at all — so it had never once
    received the automation, and nothing compared the two lists. Serving the population from `Worker`
    means a box is enrolled by the same act that creates it, so there is no second list to keep in step.

    **`uncovered` is returned beside `targets`, deliberately.** A box the automation cannot reach is a
    finding, never a skip: the workflow fails on a non-empty `uncovered`, and the admin fleet screen
    shows it. Splitting the two across separate endpoints would make the second optional, and an
    optional check for a silent omission is no check at all.

    `provider_addresses` is supplied by the caller because the workflow already holds a cloud token and
    the engine does not — asking the engine to fetch them would mean a second copy of that credential
    for a fact the caller already has.

    **Auth: staff + `fleet.view`, OR a GitHub Actions OIDC token from `worker-converge.yml`.**

    Args:
        provider_addresses (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetFleetConvergeTargetsResponse200]
    """

    kwargs = _get_kwargs(
        provider_addresses=provider_addresses,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    provider_addresses: str | Unset = UNSET,
) -> Error | GetFleetConvergeTargetsResponse200 | None:
    """Every box the fleet automation must keep current (staff).

     The enrolment registry for `worker-converge.yml`, served from the engine's own `Worker` table rather
    than from a cloud provider's label.

    **Why the source matters.** The converge used to pick its targets by asking Hetzner for servers
    tagged `role=hosting-worker`. Measured 2026-09-06: 48 servers in that account, one carried the tag,
    and a worker holding five live customer sites was not in the account at all — so it had never once
    received the automation, and nothing compared the two lists. Serving the population from `Worker`
    means a box is enrolled by the same act that creates it, so there is no second list to keep in step.

    **`uncovered` is returned beside `targets`, deliberately.** A box the automation cannot reach is a
    finding, never a skip: the workflow fails on a non-empty `uncovered`, and the admin fleet screen
    shows it. Splitting the two across separate endpoints would make the second optional, and an
    optional check for a silent omission is no check at all.

    `provider_addresses` is supplied by the caller because the workflow already holds a cloud token and
    the engine does not — asking the engine to fetch them would mean a second copy of that credential
    for a fact the caller already has.

    **Auth: staff + `fleet.view`, OR a GitHub Actions OIDC token from `worker-converge.yml`.**

    Args:
        provider_addresses (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetFleetConvergeTargetsResponse200
    """

    return sync_detailed(
        client=client,
        provider_addresses=provider_addresses,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    provider_addresses: str | Unset = UNSET,
) -> Response[Error | GetFleetConvergeTargetsResponse200]:
    """Every box the fleet automation must keep current (staff).

     The enrolment registry for `worker-converge.yml`, served from the engine's own `Worker` table rather
    than from a cloud provider's label.

    **Why the source matters.** The converge used to pick its targets by asking Hetzner for servers
    tagged `role=hosting-worker`. Measured 2026-09-06: 48 servers in that account, one carried the tag,
    and a worker holding five live customer sites was not in the account at all — so it had never once
    received the automation, and nothing compared the two lists. Serving the population from `Worker`
    means a box is enrolled by the same act that creates it, so there is no second list to keep in step.

    **`uncovered` is returned beside `targets`, deliberately.** A box the automation cannot reach is a
    finding, never a skip: the workflow fails on a non-empty `uncovered`, and the admin fleet screen
    shows it. Splitting the two across separate endpoints would make the second optional, and an
    optional check for a silent omission is no check at all.

    `provider_addresses` is supplied by the caller because the workflow already holds a cloud token and
    the engine does not — asking the engine to fetch them would mean a second copy of that credential
    for a fact the caller already has.

    **Auth: staff + `fleet.view`, OR a GitHub Actions OIDC token from `worker-converge.yml`.**

    Args:
        provider_addresses (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetFleetConvergeTargetsResponse200]
    """

    kwargs = _get_kwargs(
        provider_addresses=provider_addresses,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    provider_addresses: str | Unset = UNSET,
) -> Error | GetFleetConvergeTargetsResponse200 | None:
    """Every box the fleet automation must keep current (staff).

     The enrolment registry for `worker-converge.yml`, served from the engine's own `Worker` table rather
    than from a cloud provider's label.

    **Why the source matters.** The converge used to pick its targets by asking Hetzner for servers
    tagged `role=hosting-worker`. Measured 2026-09-06: 48 servers in that account, one carried the tag,
    and a worker holding five live customer sites was not in the account at all — so it had never once
    received the automation, and nothing compared the two lists. Serving the population from `Worker`
    means a box is enrolled by the same act that creates it, so there is no second list to keep in step.

    **`uncovered` is returned beside `targets`, deliberately.** A box the automation cannot reach is a
    finding, never a skip: the workflow fails on a non-empty `uncovered`, and the admin fleet screen
    shows it. Splitting the two across separate endpoints would make the second optional, and an
    optional check for a silent omission is no check at all.

    `provider_addresses` is supplied by the caller because the workflow already holds a cloud token and
    the engine does not — asking the engine to fetch them would mean a second copy of that credential
    for a fact the caller already has.

    **Auth: staff + `fleet.view`, OR a GitHub Actions OIDC token from `worker-converge.yml`.**

    Args:
        provider_addresses (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetFleetConvergeTargetsResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            provider_addresses=provider_addresses,
        )
    ).parsed
