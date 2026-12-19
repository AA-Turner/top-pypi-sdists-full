from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.affiliate_stats import AffiliateStats
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
    days: int | Unset = 30,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params["days"] = days

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/affiliate/stats",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AffiliateStats | Error | None:
    if response.status_code == 200:
        response_200 = AffiliateStats.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AffiliateStats | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    days: int | Unset = 30,
) -> Response[AffiliateStats | Error]:
    """Your clicks, sign-ups and paying customers per day.

     Gated on `affiliate.view`. Counts for the acting affiliate organisation over the last `days` days (1
    to 366), with a per-day series and the click-to-sign-up conversion in basis points.

    Args:
        org_id (UUID | Unset):
        days (int | Unset):  Default: 30.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AffiliateStats | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        days=days,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    days: int | Unset = 30,
) -> AffiliateStats | Error | None:
    """Your clicks, sign-ups and paying customers per day.

     Gated on `affiliate.view`. Counts for the acting affiliate organisation over the last `days` days (1
    to 366), with a per-day series and the click-to-sign-up conversion in basis points.

    Args:
        org_id (UUID | Unset):
        days (int | Unset):  Default: 30.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AffiliateStats | Error
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
        days=days,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    days: int | Unset = 30,
) -> Response[AffiliateStats | Error]:
    """Your clicks, sign-ups and paying customers per day.

     Gated on `affiliate.view`. Counts for the acting affiliate organisation over the last `days` days (1
    to 366), with a per-day series and the click-to-sign-up conversion in basis points.

    Args:
        org_id (UUID | Unset):
        days (int | Unset):  Default: 30.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AffiliateStats | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        days=days,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    days: int | Unset = 30,
) -> AffiliateStats | Error | None:
    """Your clicks, sign-ups and paying customers per day.

     Gated on `affiliate.view`. Counts for the acting affiliate organisation over the last `days` days (1
    to 366), with a per-day series and the click-to-sign-up conversion in basis points.

    Args:
        org_id (UUID | Unset):
        days (int | Unset):  Default: 30.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AffiliateStats | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
            days=days,
        )
    ).parsed
