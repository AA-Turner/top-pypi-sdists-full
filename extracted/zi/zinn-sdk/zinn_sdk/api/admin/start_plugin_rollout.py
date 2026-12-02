from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.plugin_rollout import PluginRollout
from ...models.plugin_rollout_create import PluginRolloutCreate
from ...types import Response


def _get_kwargs(
    *,
    body: PluginRolloutCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/plugin-rollouts",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | PluginRollout | None:
    if response.status_code == 202:
        response_202 = PluginRollout.from_dict(response.json())

        return response_202

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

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
) -> Response[Error | PluginRollout]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PluginRolloutCreate,
) -> Response[Error | PluginRollout]:
    """Install a plugin across many sites (staff).

     Freezes the selector into a per-site work-list and starts a durable workflow. `202` — the report is
    read back from `getPluginRollout`.

    ⛔⛔ **A rollout to every site requires `confirm` set to the exact string `ROLL OUT TO ALL SITES`.**
    The difference between "every site on the platform" and "I forgot to set a filter" must not be one
    absent parameter.

    ⛔ `409` when the rollout service is unavailable — nothing is started and nothing is recorded,
    because a `202` there would show an operator a rollout no worker will ever pick up while its rows
    sat `pending` looking like slow progress.

    Sites that are not serving, not WordPress, or on a platform with no shell are excluded or recorded
    as `unsupported` rather than attempted. Requires staff + `fleet.manage`.

    Args:
        body (PluginRolloutCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PluginRollout]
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
    body: PluginRolloutCreate,
) -> Error | PluginRollout | None:
    """Install a plugin across many sites (staff).

     Freezes the selector into a per-site work-list and starts a durable workflow. `202` — the report is
    read back from `getPluginRollout`.

    ⛔⛔ **A rollout to every site requires `confirm` set to the exact string `ROLL OUT TO ALL SITES`.**
    The difference between "every site on the platform" and "I forgot to set a filter" must not be one
    absent parameter.

    ⛔ `409` when the rollout service is unavailable — nothing is started and nothing is recorded,
    because a `202` there would show an operator a rollout no worker will ever pick up while its rows
    sat `pending` looking like slow progress.

    Sites that are not serving, not WordPress, or on a platform with no shell are excluded or recorded
    as `unsupported` rather than attempted. Requires staff + `fleet.manage`.

    Args:
        body (PluginRolloutCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PluginRollout
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PluginRolloutCreate,
) -> Response[Error | PluginRollout]:
    """Install a plugin across many sites (staff).

     Freezes the selector into a per-site work-list and starts a durable workflow. `202` — the report is
    read back from `getPluginRollout`.

    ⛔⛔ **A rollout to every site requires `confirm` set to the exact string `ROLL OUT TO ALL SITES`.**
    The difference between "every site on the platform" and "I forgot to set a filter" must not be one
    absent parameter.

    ⛔ `409` when the rollout service is unavailable — nothing is started and nothing is recorded,
    because a `202` there would show an operator a rollout no worker will ever pick up while its rows
    sat `pending` looking like slow progress.

    Sites that are not serving, not WordPress, or on a platform with no shell are excluded or recorded
    as `unsupported` rather than attempted. Requires staff + `fleet.manage`.

    Args:
        body (PluginRolloutCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PluginRollout]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: PluginRolloutCreate,
) -> Error | PluginRollout | None:
    """Install a plugin across many sites (staff).

     Freezes the selector into a per-site work-list and starts a durable workflow. `202` — the report is
    read back from `getPluginRollout`.

    ⛔⛔ **A rollout to every site requires `confirm` set to the exact string `ROLL OUT TO ALL SITES`.**
    The difference between "every site on the platform" and "I forgot to set a filter" must not be one
    absent parameter.

    ⛔ `409` when the rollout service is unavailable — nothing is started and nothing is recorded,
    because a `202` there would show an operator a rollout no worker will ever pick up while its rows
    sat `pending` looking like slow progress.

    Sites that are not serving, not WordPress, or on a platform with no shell are excluded or recorded
    as `unsupported` rather than attempted. Requires staff + `fleet.manage`.

    Args:
        body (PluginRolloutCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PluginRollout
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
