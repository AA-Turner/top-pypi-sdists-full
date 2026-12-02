from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_ads_autopilot_response_200 import GetAdsAutopilotResponse200
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/connections/{connection_id}/autopilot".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GetAdsAutopilotResponse200 | None:
    if response.status_code == 200:
        response_200 = GetAdsAutopilotResponse200.from_dict(response.json())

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
) -> Response[Error | GetAdsAutopilotResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | GetAdsAutopilotResponse200]:
    """What the autopilot does on this account.

     Gated on `ads.view` (za-14, docs/1006 §53). Each step the house autopilot runs on a customer's
    account (add a wasteful search term as a negative, pause a keyword that spent its maturity clicks
    with no conversion, add a converting search term as a phrase keyword) with the account's mode for
    it: `auto` (sent, with a 30-day Undo), `approve` (kept as a change for a person to approve) or `off`
    (never tried). Every write still passes the account's guards (good standing, spend ceilings, hold
    until a sale, ROAS target). `last_run` is what the latest finished audit did, `null` before the
    first one. Read from stored rows — never a network call in the request.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetAdsAutopilotResponse200]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | GetAdsAutopilotResponse200 | None:
    """What the autopilot does on this account.

     Gated on `ads.view` (za-14, docs/1006 §53). Each step the house autopilot runs on a customer's
    account (add a wasteful search term as a negative, pause a keyword that spent its maturity clicks
    with no conversion, add a converting search term as a phrase keyword) with the account's mode for
    it: `auto` (sent, with a 30-day Undo), `approve` (kept as a change for a person to approve) or `off`
    (never tried). Every write still passes the account's guards (good standing, spend ceilings, hold
    until a sale, ROAS target). `last_run` is what the latest finished audit did, `null` before the
    first one. Read from stored rows — never a network call in the request.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetAdsAutopilotResponse200
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | GetAdsAutopilotResponse200]:
    """What the autopilot does on this account.

     Gated on `ads.view` (za-14, docs/1006 §53). Each step the house autopilot runs on a customer's
    account (add a wasteful search term as a negative, pause a keyword that spent its maturity clicks
    with no conversion, add a converting search term as a phrase keyword) with the account's mode for
    it: `auto` (sent, with a 30-day Undo), `approve` (kept as a change for a person to approve) or `off`
    (never tried). Every write still passes the account's guards (good standing, spend ceilings, hold
    until a sale, ROAS target). `last_run` is what the latest finished audit did, `null` before the
    first one. Read from stored rows — never a network call in the request.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetAdsAutopilotResponse200]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | GetAdsAutopilotResponse200 | None:
    """What the autopilot does on this account.

     Gated on `ads.view` (za-14, docs/1006 §53). Each step the house autopilot runs on a customer's
    account (add a wasteful search term as a negative, pause a keyword that spent its maturity clicks
    with no conversion, add a converting search term as a phrase keyword) with the account's mode for
    it: `auto` (sent, with a 30-day Undo), `approve` (kept as a change for a person to approve) or `off`
    (never tried). Every write still passes the account's guards (good standing, spend ceilings, hold
    until a sale, ROAS target). `last_run` is what the latest finished audit did, `null` before the
    first one. Read from stored rows — never a network call in the request.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetAdsAutopilotResponse200
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
        )
    ).parsed
