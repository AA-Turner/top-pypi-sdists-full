from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_ads_outcomes_recovery_status import ListAdsOutcomesRecoveryStatus
from ...models.list_ads_outcomes_response_200 import ListAdsOutcomesResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    connection_id: UUID,
    *,
    recovery_status: ListAdsOutcomesRecoveryStatus | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_recovery_status: str | Unset = UNSET
    if not isinstance(recovery_status, Unset):
        json_recovery_status = recovery_status.value

    params["recovery_status"] = json_recovery_status

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/connections/{connection_id}/outcomes".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListAdsOutcomesResponse200 | None:
    if response.status_code == 200:
        response_200 = ListAdsOutcomesResponse200.from_dict(response.json())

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
) -> Response[Error | ListAdsOutcomesResponse200]:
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
    recovery_status: ListAdsOutcomesRecoveryStatus | Unset = UNSET,
) -> Response[Error | ListAdsOutcomesResponse200]:
    """The real outcomes received for this account (newest first, at most 200).

     Gated on `ads.view`. Click ids are masked to a prefix; an e-mail is never stored or returned (only
    whether a hash exists).

    Args:
        connection_id (UUID):
        recovery_status (ListAdsOutcomesRecoveryStatus | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAdsOutcomesResponse200]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        recovery_status=recovery_status,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    recovery_status: ListAdsOutcomesRecoveryStatus | Unset = UNSET,
) -> Error | ListAdsOutcomesResponse200 | None:
    """The real outcomes received for this account (newest first, at most 200).

     Gated on `ads.view`. Click ids are masked to a prefix; an e-mail is never stored or returned (only
    whether a hash exists).

    Args:
        connection_id (UUID):
        recovery_status (ListAdsOutcomesRecoveryStatus | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAdsOutcomesResponse200
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
        recovery_status=recovery_status,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    recovery_status: ListAdsOutcomesRecoveryStatus | Unset = UNSET,
) -> Response[Error | ListAdsOutcomesResponse200]:
    """The real outcomes received for this account (newest first, at most 200).

     Gated on `ads.view`. Click ids are masked to a prefix; an e-mail is never stored or returned (only
    whether a hash exists).

    Args:
        connection_id (UUID):
        recovery_status (ListAdsOutcomesRecoveryStatus | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAdsOutcomesResponse200]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        recovery_status=recovery_status,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    recovery_status: ListAdsOutcomesRecoveryStatus | Unset = UNSET,
) -> Error | ListAdsOutcomesResponse200 | None:
    """The real outcomes received for this account (newest first, at most 200).

     Gated on `ads.view`. Click ids are masked to a prefix; an e-mail is never stored or returned (only
    whether a hash exists).

    Args:
        connection_id (UUID):
        recovery_status (ListAdsOutcomesRecoveryStatus | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAdsOutcomesResponse200
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
            recovery_status=recovery_status,
        )
    ).parsed
