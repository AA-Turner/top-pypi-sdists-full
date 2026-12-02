import datetime
from http import HTTPStatus
from io import BytesIO
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.export_ads_analytics_table_by import ExportAdsAnalyticsTableBy
from ...models.export_ads_analytics_table_compare import ExportAdsAnalyticsTableCompare
from ...models.export_ads_analytics_table_file import ExportAdsAnalyticsTableFile
from ...models.export_ads_analytics_table_grain import ExportAdsAnalyticsTableGrain
from ...models.export_ads_analytics_table_range import ExportAdsAnalyticsTableRange
from ...models.export_ads_analytics_table_table import ExportAdsAnalyticsTableTable
from ...types import UNSET, File, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
    table: ExportAdsAnalyticsTableTable | Unset = ExportAdsAnalyticsTableTable.BREAKDOWN,
    file: ExportAdsAnalyticsTableFile | Unset = ExportAdsAnalyticsTableFile.CSV,
    by: ExportAdsAnalyticsTableBy | Unset = ExportAdsAnalyticsTableBy.CAMPAIGN,
    locale: str | Unset = "en",
    range_: ExportAdsAnalyticsTableRange | Unset = ExportAdsAnalyticsTableRange.VALUE_1,
    from_: datetime.date | Unset = UNSET,
    to: datetime.date | Unset = UNSET,
    compare: ExportAdsAnalyticsTableCompare | Unset = ExportAdsAnalyticsTableCompare.PREVIOUS,
    grain: ExportAdsAnalyticsTableGrain | Unset = UNSET,
    network: str | Unset = UNSET,
    connection: str | Unset = UNSET,
    campaign: str | Unset = UNSET,
    country: str | Unset = UNSET,
    device: str | Unset = UNSET,
    offering: str | Unset = UNSET,
    client_query: str | Unset = UNSET,
    currency: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    json_table: str | Unset = UNSET
    if not isinstance(table, Unset):
        json_table = table.value

    params["table"] = json_table

    json_file: str | Unset = UNSET
    if not isinstance(file, Unset):
        json_file = file.value

    params["file"] = json_file

    json_by: str | Unset = UNSET
    if not isinstance(by, Unset):
        json_by = by.value

    params["by"] = json_by

    params["locale"] = locale

    json_range_: str | Unset = UNSET
    if not isinstance(range_, Unset):
        json_range_ = range_.value

    params["range"] = json_range_

    json_from_: str | Unset = UNSET
    if not isinstance(from_, Unset):
        json_from_ = from_.isoformat()
    params["from"] = json_from_

    json_to: str | Unset = UNSET
    if not isinstance(to, Unset):
        json_to = to.isoformat()
    params["to"] = json_to

    json_compare: str | Unset = UNSET
    if not isinstance(compare, Unset):
        json_compare = compare.value

    params["compare"] = json_compare

    json_grain: str | Unset = UNSET
    if not isinstance(grain, Unset):
        json_grain = grain.value

    params["grain"] = json_grain

    params["network"] = network

    params["connection"] = connection

    params["campaign"] = campaign

    params["country"] = country

    params["device"] = device

    params["offering"] = offering

    params["client"] = client_query

    params["currency"] = currency

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/analytics/export",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | File | None:
    if response.status_code == 200:
        response_200 = File(payload=BytesIO(response.text))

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | File]:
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
    table: ExportAdsAnalyticsTableTable | Unset = ExportAdsAnalyticsTableTable.BREAKDOWN,
    file: ExportAdsAnalyticsTableFile | Unset = ExportAdsAnalyticsTableFile.CSV,
    by: ExportAdsAnalyticsTableBy | Unset = ExportAdsAnalyticsTableBy.CAMPAIGN,
    locale: str | Unset = "en",
    range_: ExportAdsAnalyticsTableRange | Unset = ExportAdsAnalyticsTableRange.VALUE_1,
    from_: datetime.date | Unset = UNSET,
    to: datetime.date | Unset = UNSET,
    compare: ExportAdsAnalyticsTableCompare | Unset = ExportAdsAnalyticsTableCompare.PREVIOUS,
    grain: ExportAdsAnalyticsTableGrain | Unset = UNSET,
    network: str | Unset = UNSET,
    connection: str | Unset = UNSET,
    campaign: str | Unset = UNSET,
    country: str | Unset = UNSET,
    device: str | Unset = UNSET,
    offering: str | Unset = UNSET,
    client_query: str | Unset = UNSET,
    currency: str | Unset = UNSET,
) -> Response[Error | File]:
    """One analytics table as CSV or XLSX, every row (za-286).

     Gated on `ads.view`, over the same filters as the analytics reads. `table`: `breakdown` (the
    leaderboard, grouped by `by`), `currencies`, `truth` (network-reported vs measured conversions per
    account), `impact_changes`, `impact_fraud`, `impact_waste` or `impact_refunds`. EVERY row is
    written, streamed - the page's 25-row page and the panels' latest 20 are page sizes, not export
    sizes. Column names are in `locale`; each money column is written twice, formatted in `locale` and
    as an integer in MINOR units of the stated currency (`... (minor units)`); ratios are plain numbers
    (ROAS 3.25, CTR in per cent). CSV is UTF-8 with a byte-order mark and guards formula-like cells with
    a leading apostrophe; XLSX is right to left for Arabic and Hebrew. Throttled per caller
    (`ads_analytics_export`, 600 per hour). A bad `table` or `file` answers `422 exportTable`.

    Args:
        org_id (UUID | Unset):
        table (ExportAdsAnalyticsTableTable | Unset):  Default:
            ExportAdsAnalyticsTableTable.BREAKDOWN.
        file (ExportAdsAnalyticsTableFile | Unset):  Default: ExportAdsAnalyticsTableFile.CSV.
        by (ExportAdsAnalyticsTableBy | Unset):  Default: ExportAdsAnalyticsTableBy.CAMPAIGN.
        locale (str | Unset):  Default: 'en'.
        range_ (ExportAdsAnalyticsTableRange | Unset):  Default:
            ExportAdsAnalyticsTableRange.VALUE_1.
        from_ (datetime.date | Unset):
        to (datetime.date | Unset):
        compare (ExportAdsAnalyticsTableCompare | Unset):  Default:
            ExportAdsAnalyticsTableCompare.PREVIOUS.
        grain (ExportAdsAnalyticsTableGrain | Unset):
        network (str | Unset):
        connection (str | Unset):
        campaign (str | Unset):
        country (str | Unset):
        device (str | Unset):
        offering (str | Unset):
        client_query (str | Unset):
        currency (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | File]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        table=table,
        file=file,
        by=by,
        locale=locale,
        range_=range_,
        from_=from_,
        to=to,
        compare=compare,
        grain=grain,
        network=network,
        connection=connection,
        campaign=campaign,
        country=country,
        device=device,
        offering=offering,
        client_query=client_query,
        currency=currency,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    table: ExportAdsAnalyticsTableTable | Unset = ExportAdsAnalyticsTableTable.BREAKDOWN,
    file: ExportAdsAnalyticsTableFile | Unset = ExportAdsAnalyticsTableFile.CSV,
    by: ExportAdsAnalyticsTableBy | Unset = ExportAdsAnalyticsTableBy.CAMPAIGN,
    locale: str | Unset = "en",
    range_: ExportAdsAnalyticsTableRange | Unset = ExportAdsAnalyticsTableRange.VALUE_1,
    from_: datetime.date | Unset = UNSET,
    to: datetime.date | Unset = UNSET,
    compare: ExportAdsAnalyticsTableCompare | Unset = ExportAdsAnalyticsTableCompare.PREVIOUS,
    grain: ExportAdsAnalyticsTableGrain | Unset = UNSET,
    network: str | Unset = UNSET,
    connection: str | Unset = UNSET,
    campaign: str | Unset = UNSET,
    country: str | Unset = UNSET,
    device: str | Unset = UNSET,
    offering: str | Unset = UNSET,
    client_query: str | Unset = UNSET,
    currency: str | Unset = UNSET,
) -> Error | File | None:
    """One analytics table as CSV or XLSX, every row (za-286).

     Gated on `ads.view`, over the same filters as the analytics reads. `table`: `breakdown` (the
    leaderboard, grouped by `by`), `currencies`, `truth` (network-reported vs measured conversions per
    account), `impact_changes`, `impact_fraud`, `impact_waste` or `impact_refunds`. EVERY row is
    written, streamed - the page's 25-row page and the panels' latest 20 are page sizes, not export
    sizes. Column names are in `locale`; each money column is written twice, formatted in `locale` and
    as an integer in MINOR units of the stated currency (`... (minor units)`); ratios are plain numbers
    (ROAS 3.25, CTR in per cent). CSV is UTF-8 with a byte-order mark and guards formula-like cells with
    a leading apostrophe; XLSX is right to left for Arabic and Hebrew. Throttled per caller
    (`ads_analytics_export`, 600 per hour). A bad `table` or `file` answers `422 exportTable`.

    Args:
        org_id (UUID | Unset):
        table (ExportAdsAnalyticsTableTable | Unset):  Default:
            ExportAdsAnalyticsTableTable.BREAKDOWN.
        file (ExportAdsAnalyticsTableFile | Unset):  Default: ExportAdsAnalyticsTableFile.CSV.
        by (ExportAdsAnalyticsTableBy | Unset):  Default: ExportAdsAnalyticsTableBy.CAMPAIGN.
        locale (str | Unset):  Default: 'en'.
        range_ (ExportAdsAnalyticsTableRange | Unset):  Default:
            ExportAdsAnalyticsTableRange.VALUE_1.
        from_ (datetime.date | Unset):
        to (datetime.date | Unset):
        compare (ExportAdsAnalyticsTableCompare | Unset):  Default:
            ExportAdsAnalyticsTableCompare.PREVIOUS.
        grain (ExportAdsAnalyticsTableGrain | Unset):
        network (str | Unset):
        connection (str | Unset):
        campaign (str | Unset):
        country (str | Unset):
        device (str | Unset):
        offering (str | Unset):
        client_query (str | Unset):
        currency (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | File
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
        table=table,
        file=file,
        by=by,
        locale=locale,
        range_=range_,
        from_=from_,
        to=to,
        compare=compare,
        grain=grain,
        network=network,
        connection=connection,
        campaign=campaign,
        country=country,
        device=device,
        offering=offering,
        client_query=client_query,
        currency=currency,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    table: ExportAdsAnalyticsTableTable | Unset = ExportAdsAnalyticsTableTable.BREAKDOWN,
    file: ExportAdsAnalyticsTableFile | Unset = ExportAdsAnalyticsTableFile.CSV,
    by: ExportAdsAnalyticsTableBy | Unset = ExportAdsAnalyticsTableBy.CAMPAIGN,
    locale: str | Unset = "en",
    range_: ExportAdsAnalyticsTableRange | Unset = ExportAdsAnalyticsTableRange.VALUE_1,
    from_: datetime.date | Unset = UNSET,
    to: datetime.date | Unset = UNSET,
    compare: ExportAdsAnalyticsTableCompare | Unset = ExportAdsAnalyticsTableCompare.PREVIOUS,
    grain: ExportAdsAnalyticsTableGrain | Unset = UNSET,
    network: str | Unset = UNSET,
    connection: str | Unset = UNSET,
    campaign: str | Unset = UNSET,
    country: str | Unset = UNSET,
    device: str | Unset = UNSET,
    offering: str | Unset = UNSET,
    client_query: str | Unset = UNSET,
    currency: str | Unset = UNSET,
) -> Response[Error | File]:
    """One analytics table as CSV or XLSX, every row (za-286).

     Gated on `ads.view`, over the same filters as the analytics reads. `table`: `breakdown` (the
    leaderboard, grouped by `by`), `currencies`, `truth` (network-reported vs measured conversions per
    account), `impact_changes`, `impact_fraud`, `impact_waste` or `impact_refunds`. EVERY row is
    written, streamed - the page's 25-row page and the panels' latest 20 are page sizes, not export
    sizes. Column names are in `locale`; each money column is written twice, formatted in `locale` and
    as an integer in MINOR units of the stated currency (`... (minor units)`); ratios are plain numbers
    (ROAS 3.25, CTR in per cent). CSV is UTF-8 with a byte-order mark and guards formula-like cells with
    a leading apostrophe; XLSX is right to left for Arabic and Hebrew. Throttled per caller
    (`ads_analytics_export`, 600 per hour). A bad `table` or `file` answers `422 exportTable`.

    Args:
        org_id (UUID | Unset):
        table (ExportAdsAnalyticsTableTable | Unset):  Default:
            ExportAdsAnalyticsTableTable.BREAKDOWN.
        file (ExportAdsAnalyticsTableFile | Unset):  Default: ExportAdsAnalyticsTableFile.CSV.
        by (ExportAdsAnalyticsTableBy | Unset):  Default: ExportAdsAnalyticsTableBy.CAMPAIGN.
        locale (str | Unset):  Default: 'en'.
        range_ (ExportAdsAnalyticsTableRange | Unset):  Default:
            ExportAdsAnalyticsTableRange.VALUE_1.
        from_ (datetime.date | Unset):
        to (datetime.date | Unset):
        compare (ExportAdsAnalyticsTableCompare | Unset):  Default:
            ExportAdsAnalyticsTableCompare.PREVIOUS.
        grain (ExportAdsAnalyticsTableGrain | Unset):
        network (str | Unset):
        connection (str | Unset):
        campaign (str | Unset):
        country (str | Unset):
        device (str | Unset):
        offering (str | Unset):
        client_query (str | Unset):
        currency (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | File]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        table=table,
        file=file,
        by=by,
        locale=locale,
        range_=range_,
        from_=from_,
        to=to,
        compare=compare,
        grain=grain,
        network=network,
        connection=connection,
        campaign=campaign,
        country=country,
        device=device,
        offering=offering,
        client_query=client_query,
        currency=currency,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    table: ExportAdsAnalyticsTableTable | Unset = ExportAdsAnalyticsTableTable.BREAKDOWN,
    file: ExportAdsAnalyticsTableFile | Unset = ExportAdsAnalyticsTableFile.CSV,
    by: ExportAdsAnalyticsTableBy | Unset = ExportAdsAnalyticsTableBy.CAMPAIGN,
    locale: str | Unset = "en",
    range_: ExportAdsAnalyticsTableRange | Unset = ExportAdsAnalyticsTableRange.VALUE_1,
    from_: datetime.date | Unset = UNSET,
    to: datetime.date | Unset = UNSET,
    compare: ExportAdsAnalyticsTableCompare | Unset = ExportAdsAnalyticsTableCompare.PREVIOUS,
    grain: ExportAdsAnalyticsTableGrain | Unset = UNSET,
    network: str | Unset = UNSET,
    connection: str | Unset = UNSET,
    campaign: str | Unset = UNSET,
    country: str | Unset = UNSET,
    device: str | Unset = UNSET,
    offering: str | Unset = UNSET,
    client_query: str | Unset = UNSET,
    currency: str | Unset = UNSET,
) -> Error | File | None:
    """One analytics table as CSV or XLSX, every row (za-286).

     Gated on `ads.view`, over the same filters as the analytics reads. `table`: `breakdown` (the
    leaderboard, grouped by `by`), `currencies`, `truth` (network-reported vs measured conversions per
    account), `impact_changes`, `impact_fraud`, `impact_waste` or `impact_refunds`. EVERY row is
    written, streamed - the page's 25-row page and the panels' latest 20 are page sizes, not export
    sizes. Column names are in `locale`; each money column is written twice, formatted in `locale` and
    as an integer in MINOR units of the stated currency (`... (minor units)`); ratios are plain numbers
    (ROAS 3.25, CTR in per cent). CSV is UTF-8 with a byte-order mark and guards formula-like cells with
    a leading apostrophe; XLSX is right to left for Arabic and Hebrew. Throttled per caller
    (`ads_analytics_export`, 600 per hour). A bad `table` or `file` answers `422 exportTable`.

    Args:
        org_id (UUID | Unset):
        table (ExportAdsAnalyticsTableTable | Unset):  Default:
            ExportAdsAnalyticsTableTable.BREAKDOWN.
        file (ExportAdsAnalyticsTableFile | Unset):  Default: ExportAdsAnalyticsTableFile.CSV.
        by (ExportAdsAnalyticsTableBy | Unset):  Default: ExportAdsAnalyticsTableBy.CAMPAIGN.
        locale (str | Unset):  Default: 'en'.
        range_ (ExportAdsAnalyticsTableRange | Unset):  Default:
            ExportAdsAnalyticsTableRange.VALUE_1.
        from_ (datetime.date | Unset):
        to (datetime.date | Unset):
        compare (ExportAdsAnalyticsTableCompare | Unset):  Default:
            ExportAdsAnalyticsTableCompare.PREVIOUS.
        grain (ExportAdsAnalyticsTableGrain | Unset):
        network (str | Unset):
        connection (str | Unset):
        campaign (str | Unset):
        country (str | Unset):
        device (str | Unset):
        offering (str | Unset):
        client_query (str | Unset):
        currency (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | File
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
            table=table,
            file=file,
            by=by,
            locale=locale,
            range_=range_,
            from_=from_,
            to=to,
            compare=compare,
            grain=grain,
            network=network,
            connection=connection,
            campaign=campaign,
            country=country,
            device=device,
            offering=offering,
            client_query=client_query,
            currency=currency,
        )
    ).parsed
