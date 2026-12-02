import datetime
from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_ads_shield_clicks_response_200 import ListAdsShieldClicksResponse200
from ...models.list_ads_shield_clicks_verdict import ListAdsShieldClicksVerdict
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
    verdict: ListAdsShieldClicksVerdict | Unset = UNSET,
    before: datetime.datetime | Unset = UNSET,
    limit: int | Unset = 50,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    json_verdict: str | Unset = UNSET
    if not isinstance(verdict, Unset):
        json_verdict = verdict.value

    params["verdict"] = json_verdict

    json_before: str | Unset = UNSET
    if not isinstance(before, Unset):
        json_before = before.isoformat()
    params["before"] = json_before

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/shield/clicks",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListAdsShieldClicksResponse200 | None:
    if response.status_code == 200:
        response_200 = ListAdsShieldClicksResponse200.from_dict(response.json())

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
) -> Response[Error | ListAdsShieldClicksResponse200]:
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
    verdict: ListAdsShieldClicksVerdict | Unset = UNSET,
    before: datetime.datetime | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[Error | ListAdsShieldClicksResponse200]:
    """Scored paid clicks on the organisation's hosted sites, newest first.

     Gated on `ads.view`. Each click carries its score (0-100), the reasons and an estimated cost. The
    visitor's address is never returned whole — only its network (`ip_masked`) and only while the claim-
    window evidence is kept (60 days); after that it is blanked.

    Args:
        org_id (UUID | Unset):
        verdict (ListAdsShieldClicksVerdict | Unset):
        before (datetime.datetime | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAdsShieldClicksResponse200]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        verdict=verdict,
        before=before,
        limit=limit,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    verdict: ListAdsShieldClicksVerdict | Unset = UNSET,
    before: datetime.datetime | Unset = UNSET,
    limit: int | Unset = 50,
) -> Error | ListAdsShieldClicksResponse200 | None:
    """Scored paid clicks on the organisation's hosted sites, newest first.

     Gated on `ads.view`. Each click carries its score (0-100), the reasons and an estimated cost. The
    visitor's address is never returned whole — only its network (`ip_masked`) and only while the claim-
    window evidence is kept (60 days); after that it is blanked.

    Args:
        org_id (UUID | Unset):
        verdict (ListAdsShieldClicksVerdict | Unset):
        before (datetime.datetime | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAdsShieldClicksResponse200
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
        verdict=verdict,
        before=before,
        limit=limit,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    verdict: ListAdsShieldClicksVerdict | Unset = UNSET,
    before: datetime.datetime | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[Error | ListAdsShieldClicksResponse200]:
    """Scored paid clicks on the organisation's hosted sites, newest first.

     Gated on `ads.view`. Each click carries its score (0-100), the reasons and an estimated cost. The
    visitor's address is never returned whole — only its network (`ip_masked`) and only while the claim-
    window evidence is kept (60 days); after that it is blanked.

    Args:
        org_id (UUID | Unset):
        verdict (ListAdsShieldClicksVerdict | Unset):
        before (datetime.datetime | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAdsShieldClicksResponse200]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        verdict=verdict,
        before=before,
        limit=limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    verdict: ListAdsShieldClicksVerdict | Unset = UNSET,
    before: datetime.datetime | Unset = UNSET,
    limit: int | Unset = 50,
) -> Error | ListAdsShieldClicksResponse200 | None:
    """Scored paid clicks on the organisation's hosted sites, newest first.

     Gated on `ads.view`. Each click carries its score (0-100), the reasons and an estimated cost. The
    visitor's address is never returned whole — only its network (`ip_masked`) and only while the claim-
    window evidence is kept (60 days); after that it is blanked.

    Args:
        org_id (UUID | Unset):
        verdict (ListAdsShieldClicksVerdict | Unset):
        before (datetime.datetime | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAdsShieldClicksResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
            verdict=verdict,
            before=before,
            limit=limit,
        )
    ).parsed
