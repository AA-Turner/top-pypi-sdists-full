from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_ads_rule_runs_response_200 import ListAdsRuleRunsResponse200
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
    rule_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/connections/{connection_id}/rules/{rule_id}/runs".format(
            connection_id=quote(str(connection_id), safe=""),
            rule_id=quote(str(rule_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListAdsRuleRunsResponse200 | None:
    if response.status_code == 200:
        response_200 = ListAdsRuleRunsResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ListAdsRuleRunsResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    connection_id: UUID,
    rule_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListAdsRuleRunsResponse200]:
    """A rule's run log — every run, what it read and what it did (za-196).

     Gated on `ads.view`. Newest first, the last 90 days. Each run says how many campaigns it checked
    and, for every campaign that met the condition, the reading and the outcome: `applied` / `queued`
    (waiting for approval) / `refused` (a guard said no — `reason` is its code) / `cooldown` /
    `ownerLocked` / `learning` / `notified` / `failed`, with the change id to approve or undo.

    Args:
        connection_id (UUID):
        rule_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAdsRuleRunsResponse200]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        rule_id=rule_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    rule_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | ListAdsRuleRunsResponse200 | None:
    """A rule's run log — every run, what it read and what it did (za-196).

     Gated on `ads.view`. Newest first, the last 90 days. Each run says how many campaigns it checked
    and, for every campaign that met the condition, the reading and the outcome: `applied` / `queued`
    (waiting for approval) / `refused` (a guard said no — `reason` is its code) / `cooldown` /
    `ownerLocked` / `learning` / `notified` / `failed`, with the change id to approve or undo.

    Args:
        connection_id (UUID):
        rule_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAdsRuleRunsResponse200
    """

    return sync_detailed(
        connection_id=connection_id,
        rule_id=rule_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    rule_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListAdsRuleRunsResponse200]:
    """A rule's run log — every run, what it read and what it did (za-196).

     Gated on `ads.view`. Newest first, the last 90 days. Each run says how many campaigns it checked
    and, for every campaign that met the condition, the reading and the outcome: `applied` / `queued`
    (waiting for approval) / `refused` (a guard said no — `reason` is its code) / `cooldown` /
    `ownerLocked` / `learning` / `notified` / `failed`, with the change id to approve or undo.

    Args:
        connection_id (UUID):
        rule_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAdsRuleRunsResponse200]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        rule_id=rule_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    rule_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | ListAdsRuleRunsResponse200 | None:
    """A rule's run log — every run, what it read and what it did (za-196).

     Gated on `ads.view`. Newest first, the last 90 days. Each run says how many campaigns it checked
    and, for every campaign that met the condition, the reading and the outcome: `applied` / `queued`
    (waiting for approval) / `refused` (a guard said no — `reason` is its code) / `cooldown` /
    `ownerLocked` / `learning` / `notified` / `failed`, with the change id to approve or undo.

    Args:
        connection_id (UUID):
        rule_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAdsRuleRunsResponse200
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            rule_id=rule_id,
            client=client,
        )
    ).parsed
