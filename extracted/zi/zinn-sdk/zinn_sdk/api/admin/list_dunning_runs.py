from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_dunning_runs_response_200 import ListDunningRunsResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    status: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["status"] = status

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/dunning/runs",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListDunningRunsResponse200 | None:
    if response.status_code == 200:
        response_200 = ListDunningRunsResponse200.from_dict(response.json())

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
) -> Response[Error | ListDunningRunsResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    status: str | Unset = UNSET,
) -> Response[Error | ListDunningRunsResponse200]:
    """Who is on a ladder right now, and at which rung (staff).

     Runs across every tenant, **oldest first** — the run climbing longest is the one closest to
    suspending a paying customer. Requires staff + `billing.entitlement.manage`.

    `steps_total` is the PINNED version's rung count, not the policy's current one: a run that started
    on v1 is climbing v1's ladder however many rungs v3 has.

    Args:
        status (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListDunningRunsResponse200]
    """

    kwargs = _get_kwargs(
        status=status,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    status: str | Unset = UNSET,
) -> Error | ListDunningRunsResponse200 | None:
    """Who is on a ladder right now, and at which rung (staff).

     Runs across every tenant, **oldest first** — the run climbing longest is the one closest to
    suspending a paying customer. Requires staff + `billing.entitlement.manage`.

    `steps_total` is the PINNED version's rung count, not the policy's current one: a run that started
    on v1 is climbing v1's ladder however many rungs v3 has.

    Args:
        status (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListDunningRunsResponse200
    """

    return sync_detailed(
        client=client,
        status=status,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    status: str | Unset = UNSET,
) -> Response[Error | ListDunningRunsResponse200]:
    """Who is on a ladder right now, and at which rung (staff).

     Runs across every tenant, **oldest first** — the run climbing longest is the one closest to
    suspending a paying customer. Requires staff + `billing.entitlement.manage`.

    `steps_total` is the PINNED version's rung count, not the policy's current one: a run that started
    on v1 is climbing v1's ladder however many rungs v3 has.

    Args:
        status (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListDunningRunsResponse200]
    """

    kwargs = _get_kwargs(
        status=status,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    status: str | Unset = UNSET,
) -> Error | ListDunningRunsResponse200 | None:
    """Who is on a ladder right now, and at which rung (staff).

     Runs across every tenant, **oldest first** — the run climbing longest is the one closest to
    suspending a paying customer. Requires staff + `billing.entitlement.manage`.

    `steps_total` is the PINNED version's rung count, not the policy's current one: a run that started
    on v1 is climbing v1's ladder however many rungs v3 has.

    Args:
        status (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListDunningRunsResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            status=status,
        )
    ).parsed
