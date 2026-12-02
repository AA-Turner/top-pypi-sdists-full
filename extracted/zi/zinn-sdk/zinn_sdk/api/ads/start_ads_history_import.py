from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_history_import import AdsHistoryImport
from ...models.error import Error
from ...models.start_ads_history_import_body import StartAdsHistoryImportBody
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
    *,
    body: StartAdsHistoryImportBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/connections/{connection_id}/history-imports".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdsHistoryImport | Error | None:
    if response.status_code == 202:
        response_202 = AdsHistoryImport.from_dict(response.json())

        return response_202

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
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: StartAdsHistoryImportBody,
) -> Response[AdsHistoryImport | Error]:
    """Import an older ad account's history and the revenue to seed the autopilot's starting values.

     Gated on `ads.manage`; audit action `ads.history_import_start`. Reads the older account
    (`source_connection_id`, a Google Ads or Microsoft Advertising connection of the SAME organisation,
    read-only) month by month in a resumable workflow, with the revenue Zinn® Ads already holds
    (`first_party`), an uploaded CSV (`csv`: `source,country,device,revenue,customers`, at most 2 MB) or
    none. It seeds a target CPA and ROAS, the countries to start with and to exclude, and device bid
    modifiers, each with its evidence. Account seeds become pending changes in the approval queue;
    nothing is written to an ad account here. A source in another organisation answers 422
    `sourceNotYours` (or 404 when the caller cannot see it). Other 422 codes: `sameAccount`,
    `sourceUnsupported`, `badRevenueSource`, `nothingToImport`, `badThreshold`, `csvTooLarge`,
    `badCsvHeader`, `badCsvCountry`, `badCsvDevice`, `badCsvAmount`, `emptyCsv`.

    Args:
        connection_id (UUID):
        body (StartAdsHistoryImportBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsHistoryImport | Error]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: StartAdsHistoryImportBody,
) -> AdsHistoryImport | Error | None:
    """Import an older ad account's history and the revenue to seed the autopilot's starting values.

     Gated on `ads.manage`; audit action `ads.history_import_start`. Reads the older account
    (`source_connection_id`, a Google Ads or Microsoft Advertising connection of the SAME organisation,
    read-only) month by month in a resumable workflow, with the revenue Zinn® Ads already holds
    (`first_party`), an uploaded CSV (`csv`: `source,country,device,revenue,customers`, at most 2 MB) or
    none. It seeds a target CPA and ROAS, the countries to start with and to exclude, and device bid
    modifiers, each with its evidence. Account seeds become pending changes in the approval queue;
    nothing is written to an ad account here. A source in another organisation answers 422
    `sourceNotYours` (or 404 when the caller cannot see it). Other 422 codes: `sameAccount`,
    `sourceUnsupported`, `badRevenueSource`, `nothingToImport`, `badThreshold`, `csvTooLarge`,
    `badCsvHeader`, `badCsvCountry`, `badCsvDevice`, `badCsvAmount`, `emptyCsv`.

    Args:
        connection_id (UUID):
        body (StartAdsHistoryImportBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsHistoryImport | Error
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: StartAdsHistoryImportBody,
) -> Response[AdsHistoryImport | Error]:
    """Import an older ad account's history and the revenue to seed the autopilot's starting values.

     Gated on `ads.manage`; audit action `ads.history_import_start`. Reads the older account
    (`source_connection_id`, a Google Ads or Microsoft Advertising connection of the SAME organisation,
    read-only) month by month in a resumable workflow, with the revenue Zinn® Ads already holds
    (`first_party`), an uploaded CSV (`csv`: `source,country,device,revenue,customers`, at most 2 MB) or
    none. It seeds a target CPA and ROAS, the countries to start with and to exclude, and device bid
    modifiers, each with its evidence. Account seeds become pending changes in the approval queue;
    nothing is written to an ad account here. A source in another organisation answers 422
    `sourceNotYours` (or 404 when the caller cannot see it). Other 422 codes: `sameAccount`,
    `sourceUnsupported`, `badRevenueSource`, `nothingToImport`, `badThreshold`, `csvTooLarge`,
    `badCsvHeader`, `badCsvCountry`, `badCsvDevice`, `badCsvAmount`, `emptyCsv`.

    Args:
        connection_id (UUID):
        body (StartAdsHistoryImportBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsHistoryImport | Error]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: StartAdsHistoryImportBody,
) -> AdsHistoryImport | Error | None:
    """Import an older ad account's history and the revenue to seed the autopilot's starting values.

     Gated on `ads.manage`; audit action `ads.history_import_start`. Reads the older account
    (`source_connection_id`, a Google Ads or Microsoft Advertising connection of the SAME organisation,
    read-only) month by month in a resumable workflow, with the revenue Zinn® Ads already holds
    (`first_party`), an uploaded CSV (`csv`: `source,country,device,revenue,customers`, at most 2 MB) or
    none. It seeds a target CPA and ROAS, the countries to start with and to exclude, and device bid
    modifiers, each with its evidence. Account seeds become pending changes in the approval queue;
    nothing is written to an ad account here. A source in another organisation answers 422
    `sourceNotYours` (or 404 when the caller cannot see it). Other 422 codes: `sameAccount`,
    `sourceUnsupported`, `badRevenueSource`, `nothingToImport`, `badThreshold`, `csvTooLarge`,
    `badCsvHeader`, `badCsvCountry`, `badCsvDevice`, `badCsvAmount`, `emptyCsv`.

    Args:
        connection_id (UUID):
        body (StartAdsHistoryImportBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsHistoryImport | Error
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
            body=body,
        )
    ).parsed
