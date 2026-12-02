from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_ads_experiments_response_200 import ListAdsExperimentsResponse200
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/connections/{connection_id}/experiments".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListAdsExperimentsResponse200 | None:
    if response.status_code == 200:
        response_200 = ListAdsExperimentsResponse200.from_dict(response.json())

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
) -> Response[Error | ListAdsExperimentsResponse200]:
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
) -> Response[Error | ListAdsExperimentsResponse200]:
    """The account's dated budget tests (za-193).

     Gated on `ads.view`. Every budget test of the connection, newest first: its state
    (`awaiting_approval`, `starting`, `running`, `ended`, `failed`, or the change's own status once
    rejected or undone), the campaigns with their budget before and during the test, the step in
    percent, the days, its change and — once applied — its dated review with the verdict and the keep /
    revert / extend offer. `supported` is false for a network other than Google Ads; `campaigns` are the
    campaigns with stored figures a new test can cover. Read from our own rows — never a network call
    (docs/1006 §69). The same rows answer the MCP tool `ads_experiment_read`.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAdsExperimentsResponse200]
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
) -> Error | ListAdsExperimentsResponse200 | None:
    """The account's dated budget tests (za-193).

     Gated on `ads.view`. Every budget test of the connection, newest first: its state
    (`awaiting_approval`, `starting`, `running`, `ended`, `failed`, or the change's own status once
    rejected or undone), the campaigns with their budget before and during the test, the step in
    percent, the days, its change and — once applied — its dated review with the verdict and the keep /
    revert / extend offer. `supported` is false for a network other than Google Ads; `campaigns` are the
    campaigns with stored figures a new test can cover. Read from our own rows — never a network call
    (docs/1006 §69). The same rows answer the MCP tool `ads_experiment_read`.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAdsExperimentsResponse200
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListAdsExperimentsResponse200]:
    """The account's dated budget tests (za-193).

     Gated on `ads.view`. Every budget test of the connection, newest first: its state
    (`awaiting_approval`, `starting`, `running`, `ended`, `failed`, or the change's own status once
    rejected or undone), the campaigns with their budget before and during the test, the step in
    percent, the days, its change and — once applied — its dated review with the verdict and the keep /
    revert / extend offer. `supported` is false for a network other than Google Ads; `campaigns` are the
    campaigns with stored figures a new test can cover. Read from our own rows — never a network call
    (docs/1006 §69). The same rows answer the MCP tool `ads_experiment_read`.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAdsExperimentsResponse200]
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
) -> Error | ListAdsExperimentsResponse200 | None:
    """The account's dated budget tests (za-193).

     Gated on `ads.view`. Every budget test of the connection, newest first: its state
    (`awaiting_approval`, `starting`, `running`, `ended`, `failed`, or the change's own status once
    rejected or undone), the campaigns with their budget before and during the test, the step in
    percent, the days, its change and — once applied — its dated review with the verdict and the keep /
    revert / extend offer. `supported` is false for a network other than Google Ads; `campaigns` are the
    campaigns with stored figures a new test can cover. Read from our own rows — never a network call
    (docs/1006 §69). The same rows answer the MCP tool `ads_experiment_read`.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAdsExperimentsResponse200
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
        )
    ).parsed
