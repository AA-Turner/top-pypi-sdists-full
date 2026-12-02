from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_ads_connection_audits_response_200 import ListAdsConnectionAuditsResponse200
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/connections/{connection_id}/audits".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListAdsConnectionAuditsResponse200 | None:
    if response.status_code == 200:
        response_200 = ListAdsConnectionAuditsResponse200.from_dict(response.json())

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
) -> Response[Error | ListAdsConnectionAuditsResponse200]:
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
) -> Response[Error | ListAdsConnectionAuditsResponse200]:
    """The connection's recent audit runs (newest first, at most 20).

     Gated on `ads.view`. Counts only: `summary.proposed` changes waiting for approval, `summary.applied`
    sent on autopilot, `summary.found` per kind (negative, keyword, pause). A run that could not read
    the account carries `summary.failure` (a `VendorFailure`: the customer's own network named, with its
    status or billing page).

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAdsConnectionAuditsResponse200]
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
) -> Error | ListAdsConnectionAuditsResponse200 | None:
    """The connection's recent audit runs (newest first, at most 20).

     Gated on `ads.view`. Counts only: `summary.proposed` changes waiting for approval, `summary.applied`
    sent on autopilot, `summary.found` per kind (negative, keyword, pause). A run that could not read
    the account carries `summary.failure` (a `VendorFailure`: the customer's own network named, with its
    status or billing page).

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAdsConnectionAuditsResponse200
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListAdsConnectionAuditsResponse200]:
    """The connection's recent audit runs (newest first, at most 20).

     Gated on `ads.view`. Counts only: `summary.proposed` changes waiting for approval, `summary.applied`
    sent on autopilot, `summary.found` per kind (negative, keyword, pause). A run that could not read
    the account carries `summary.failure` (a `VendorFailure`: the customer's own network named, with its
    status or billing page).

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAdsConnectionAuditsResponse200]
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
) -> Error | ListAdsConnectionAuditsResponse200 | None:
    """The connection's recent audit runs (newest first, at most 20).

     Gated on `ads.view`. Counts only: `summary.proposed` changes waiting for approval, `summary.applied`
    sent on autopilot, `summary.found` per kind (negative, keyword, pause). A run that could not read
    the account carries `summary.failure` (a `VendorFailure`: the customer's own network named, with its
    status or billing page).

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAdsConnectionAuditsResponse200
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
        )
    ).parsed
