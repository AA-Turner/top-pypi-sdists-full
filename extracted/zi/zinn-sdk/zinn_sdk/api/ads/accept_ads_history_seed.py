from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.accept_ads_history_seed_body import AcceptAdsHistorySeedBody
from ...models.accept_ads_history_seed_key import AcceptAdsHistorySeedKey
from ...models.ads_history_import import AdsHistoryImport
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    import_id: UUID,
    key: AcceptAdsHistorySeedKey,
    *,
    body: AcceptAdsHistorySeedBody | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/history-imports/{import_id}/seeds/{key}/accept".format(
            import_id=quote(str(import_id), safe=""),
            key=quote(str(key), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdsHistoryImport | Error | None:
    if response.status_code == 200:
        response_200 = AdsHistoryImport.from_dict(response.json())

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
) -> Response[AdsHistoryImport | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    import_id: UUID,
    key: AcceptAdsHistorySeedKey,
    *,
    client: AuthenticatedClient | Client,
    body: AcceptAdsHistorySeedBody | Unset = UNSET,
) -> Response[AdsHistoryImport | Error]:
    """Accept one seeded Zinn® Ads setting (countries to start with, countries to exclude, target ROAS).

     Gated on `ads.manage`; audit action `ads.history_seed_accept`. Writes the seed to the ad account's
    Zinn® Ads settings: `start_countries` ADDS its countries to the markets and removes none
    (OWNERFIX-A); a market is removed only when it is listed in `drop`, and only a country in the seed's
    `value.drop` (spent, nothing back) can be (422 `badDrop` otherwise). The seed records `added` and
    `dropped`, as does the audit entry. `excluded_countries` adds to the customer's own exclusion list,
    `roas_target_pct` sets the ROAS target. An account seed is approved in the change queue instead; it
    answers 422 `noSuchSeed`.

    Args:
        import_id (UUID):
        key (AcceptAdsHistorySeedKey):
        body (AcceptAdsHistorySeedBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsHistoryImport | Error]
    """

    kwargs = _get_kwargs(
        import_id=import_id,
        key=key,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    import_id: UUID,
    key: AcceptAdsHistorySeedKey,
    *,
    client: AuthenticatedClient | Client,
    body: AcceptAdsHistorySeedBody | Unset = UNSET,
) -> AdsHistoryImport | Error | None:
    """Accept one seeded Zinn® Ads setting (countries to start with, countries to exclude, target ROAS).

     Gated on `ads.manage`; audit action `ads.history_seed_accept`. Writes the seed to the ad account's
    Zinn® Ads settings: `start_countries` ADDS its countries to the markets and removes none
    (OWNERFIX-A); a market is removed only when it is listed in `drop`, and only a country in the seed's
    `value.drop` (spent, nothing back) can be (422 `badDrop` otherwise). The seed records `added` and
    `dropped`, as does the audit entry. `excluded_countries` adds to the customer's own exclusion list,
    `roas_target_pct` sets the ROAS target. An account seed is approved in the change queue instead; it
    answers 422 `noSuchSeed`.

    Args:
        import_id (UUID):
        key (AcceptAdsHistorySeedKey):
        body (AcceptAdsHistorySeedBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsHistoryImport | Error
    """

    return sync_detailed(
        import_id=import_id,
        key=key,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    import_id: UUID,
    key: AcceptAdsHistorySeedKey,
    *,
    client: AuthenticatedClient | Client,
    body: AcceptAdsHistorySeedBody | Unset = UNSET,
) -> Response[AdsHistoryImport | Error]:
    """Accept one seeded Zinn® Ads setting (countries to start with, countries to exclude, target ROAS).

     Gated on `ads.manage`; audit action `ads.history_seed_accept`. Writes the seed to the ad account's
    Zinn® Ads settings: `start_countries` ADDS its countries to the markets and removes none
    (OWNERFIX-A); a market is removed only when it is listed in `drop`, and only a country in the seed's
    `value.drop` (spent, nothing back) can be (422 `badDrop` otherwise). The seed records `added` and
    `dropped`, as does the audit entry. `excluded_countries` adds to the customer's own exclusion list,
    `roas_target_pct` sets the ROAS target. An account seed is approved in the change queue instead; it
    answers 422 `noSuchSeed`.

    Args:
        import_id (UUID):
        key (AcceptAdsHistorySeedKey):
        body (AcceptAdsHistorySeedBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsHistoryImport | Error]
    """

    kwargs = _get_kwargs(
        import_id=import_id,
        key=key,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    import_id: UUID,
    key: AcceptAdsHistorySeedKey,
    *,
    client: AuthenticatedClient | Client,
    body: AcceptAdsHistorySeedBody | Unset = UNSET,
) -> AdsHistoryImport | Error | None:
    """Accept one seeded Zinn® Ads setting (countries to start with, countries to exclude, target ROAS).

     Gated on `ads.manage`; audit action `ads.history_seed_accept`. Writes the seed to the ad account's
    Zinn® Ads settings: `start_countries` ADDS its countries to the markets and removes none
    (OWNERFIX-A); a market is removed only when it is listed in `drop`, and only a country in the seed's
    `value.drop` (spent, nothing back) can be (422 `badDrop` otherwise). The seed records `added` and
    `dropped`, as does the audit entry. `excluded_countries` adds to the customer's own exclusion list,
    `roas_target_pct` sets the ROAS target. An account seed is approved in the change queue instead; it
    answers 422 `noSuchSeed`.

    Args:
        import_id (UUID):
        key (AcceptAdsHistorySeedKey):
        body (AcceptAdsHistorySeedBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsHistoryImport | Error
    """

    return (
        await asyncio_detailed(
            import_id=import_id,
            key=key,
            client=client,
            body=body,
        )
    ).parsed
