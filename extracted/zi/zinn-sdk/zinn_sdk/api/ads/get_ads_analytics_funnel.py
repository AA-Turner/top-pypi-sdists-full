import datetime
from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_ads_analytics_funnel_compare import GetAdsAnalyticsFunnelCompare
from ...models.get_ads_analytics_funnel_grain import GetAdsAnalyticsFunnelGrain
from ...models.get_ads_analytics_funnel_range import GetAdsAnalyticsFunnelRange
from ...models.get_ads_analytics_funnel_response_200 import GetAdsAnalyticsFunnelResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
    range_: GetAdsAnalyticsFunnelRange | Unset = GetAdsAnalyticsFunnelRange.VALUE_1,
    from_: datetime.date | Unset = UNSET,
    to: datetime.date | Unset = UNSET,
    compare: GetAdsAnalyticsFunnelCompare | Unset = GetAdsAnalyticsFunnelCompare.PREVIOUS,
    grain: GetAdsAnalyticsFunnelGrain | Unset = UNSET,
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
        "url": "/v1/ads/analytics/funnel",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GetAdsAnalyticsFunnelResponse200 | None:
    if response.status_code == 200:
        response_200 = GetAdsAnalyticsFunnelResponse200.from_dict(response.json())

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
) -> Response[Error | GetAdsAnalyticsFunnelResponse200]:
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
    range_: GetAdsAnalyticsFunnelRange | Unset = GetAdsAnalyticsFunnelRange.VALUE_1,
    from_: datetime.date | Unset = UNSET,
    to: datetime.date | Unset = UNSET,
    compare: GetAdsAnalyticsFunnelCompare | Unset = GetAdsAnalyticsFunnelCompare.PREVIOUS,
    grain: GetAdsAnalyticsFunnelGrain | Unset = UNSET,
    network: str | Unset = UNSET,
    connection: str | Unset = UNSET,
    campaign: str | Unset = UNSET,
    country: str | Unset = UNSET,
    device: str | Unset = UNSET,
    offering: str | Unset = UNSET,
    client_query: str | Unset = UNSET,
    currency: str | Unset = UNSET,
) -> Response[Error | GetAdsAnalyticsFunnelResponse200]:
    """The funnel impression -> click -> conversion -> paid, and the customer's own measured outcomes
    beside the network's conversions (za-282).

     Over the same filters as the other analytics reads. Impressions, clicks and conversions are the
    networks' stored daily figures under every filter. `paid` is the sales (purchases and upgrades, not
    refunded in full) the customer's OWN source recorded (store, checkout, plugin, CRM or the events
    API); a sale recorded on more than one ad account counts once per organisation. `truth` puts, per ad
    account that has ever sent an outcome, the conversions the network counted beside the outcomes the
    customer's own source recorded on the same days (the kinds the account's tracking settings compare),
    the gap, and the latest daily tracking-truth check. An account that never sent an outcome has no
    truth (never zero): it is counted in `untracked_accounts` and left out of both sides. Outcomes carry
    no campaign, country, device or product/site: with any of those filters `attributable` is false,
    `not_split_by` names them, `truth` and the `paid` step are null. Gated on `ads.view` over the
    organisations the person can view; `org_id` narrows to that organisation and its client
    organisations. Outcomes are windowed on each ad account's own day, in the account's stored time zone
    (UTC when none is stored yet), the same days as the network's figures and the daily tracking-truth
    check. A person who may view no organisation is refused (404), never answered with an empty frame.
    Stored rows only, never a network call. Money is integer micros of the reporting `currency` at the
    current stored rate (`fx`).

    Args:
        org_id (UUID | Unset):
        range_ (GetAdsAnalyticsFunnelRange | Unset):  Default: GetAdsAnalyticsFunnelRange.VALUE_1.
        from_ (datetime.date | Unset):
        to (datetime.date | Unset):
        compare (GetAdsAnalyticsFunnelCompare | Unset):  Default:
            GetAdsAnalyticsFunnelCompare.PREVIOUS.
        grain (GetAdsAnalyticsFunnelGrain | Unset):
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
        Response[Error | GetAdsAnalyticsFunnelResponse200]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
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
    range_: GetAdsAnalyticsFunnelRange | Unset = GetAdsAnalyticsFunnelRange.VALUE_1,
    from_: datetime.date | Unset = UNSET,
    to: datetime.date | Unset = UNSET,
    compare: GetAdsAnalyticsFunnelCompare | Unset = GetAdsAnalyticsFunnelCompare.PREVIOUS,
    grain: GetAdsAnalyticsFunnelGrain | Unset = UNSET,
    network: str | Unset = UNSET,
    connection: str | Unset = UNSET,
    campaign: str | Unset = UNSET,
    country: str | Unset = UNSET,
    device: str | Unset = UNSET,
    offering: str | Unset = UNSET,
    client_query: str | Unset = UNSET,
    currency: str | Unset = UNSET,
) -> Error | GetAdsAnalyticsFunnelResponse200 | None:
    """The funnel impression -> click -> conversion -> paid, and the customer's own measured outcomes
    beside the network's conversions (za-282).

     Over the same filters as the other analytics reads. Impressions, clicks and conversions are the
    networks' stored daily figures under every filter. `paid` is the sales (purchases and upgrades, not
    refunded in full) the customer's OWN source recorded (store, checkout, plugin, CRM or the events
    API); a sale recorded on more than one ad account counts once per organisation. `truth` puts, per ad
    account that has ever sent an outcome, the conversions the network counted beside the outcomes the
    customer's own source recorded on the same days (the kinds the account's tracking settings compare),
    the gap, and the latest daily tracking-truth check. An account that never sent an outcome has no
    truth (never zero): it is counted in `untracked_accounts` and left out of both sides. Outcomes carry
    no campaign, country, device or product/site: with any of those filters `attributable` is false,
    `not_split_by` names them, `truth` and the `paid` step are null. Gated on `ads.view` over the
    organisations the person can view; `org_id` narrows to that organisation and its client
    organisations. Outcomes are windowed on each ad account's own day, in the account's stored time zone
    (UTC when none is stored yet), the same days as the network's figures and the daily tracking-truth
    check. A person who may view no organisation is refused (404), never answered with an empty frame.
    Stored rows only, never a network call. Money is integer micros of the reporting `currency` at the
    current stored rate (`fx`).

    Args:
        org_id (UUID | Unset):
        range_ (GetAdsAnalyticsFunnelRange | Unset):  Default: GetAdsAnalyticsFunnelRange.VALUE_1.
        from_ (datetime.date | Unset):
        to (datetime.date | Unset):
        compare (GetAdsAnalyticsFunnelCompare | Unset):  Default:
            GetAdsAnalyticsFunnelCompare.PREVIOUS.
        grain (GetAdsAnalyticsFunnelGrain | Unset):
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
        Error | GetAdsAnalyticsFunnelResponse200
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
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
    range_: GetAdsAnalyticsFunnelRange | Unset = GetAdsAnalyticsFunnelRange.VALUE_1,
    from_: datetime.date | Unset = UNSET,
    to: datetime.date | Unset = UNSET,
    compare: GetAdsAnalyticsFunnelCompare | Unset = GetAdsAnalyticsFunnelCompare.PREVIOUS,
    grain: GetAdsAnalyticsFunnelGrain | Unset = UNSET,
    network: str | Unset = UNSET,
    connection: str | Unset = UNSET,
    campaign: str | Unset = UNSET,
    country: str | Unset = UNSET,
    device: str | Unset = UNSET,
    offering: str | Unset = UNSET,
    client_query: str | Unset = UNSET,
    currency: str | Unset = UNSET,
) -> Response[Error | GetAdsAnalyticsFunnelResponse200]:
    """The funnel impression -> click -> conversion -> paid, and the customer's own measured outcomes
    beside the network's conversions (za-282).

     Over the same filters as the other analytics reads. Impressions, clicks and conversions are the
    networks' stored daily figures under every filter. `paid` is the sales (purchases and upgrades, not
    refunded in full) the customer's OWN source recorded (store, checkout, plugin, CRM or the events
    API); a sale recorded on more than one ad account counts once per organisation. `truth` puts, per ad
    account that has ever sent an outcome, the conversions the network counted beside the outcomes the
    customer's own source recorded on the same days (the kinds the account's tracking settings compare),
    the gap, and the latest daily tracking-truth check. An account that never sent an outcome has no
    truth (never zero): it is counted in `untracked_accounts` and left out of both sides. Outcomes carry
    no campaign, country, device or product/site: with any of those filters `attributable` is false,
    `not_split_by` names them, `truth` and the `paid` step are null. Gated on `ads.view` over the
    organisations the person can view; `org_id` narrows to that organisation and its client
    organisations. Outcomes are windowed on each ad account's own day, in the account's stored time zone
    (UTC when none is stored yet), the same days as the network's figures and the daily tracking-truth
    check. A person who may view no organisation is refused (404), never answered with an empty frame.
    Stored rows only, never a network call. Money is integer micros of the reporting `currency` at the
    current stored rate (`fx`).

    Args:
        org_id (UUID | Unset):
        range_ (GetAdsAnalyticsFunnelRange | Unset):  Default: GetAdsAnalyticsFunnelRange.VALUE_1.
        from_ (datetime.date | Unset):
        to (datetime.date | Unset):
        compare (GetAdsAnalyticsFunnelCompare | Unset):  Default:
            GetAdsAnalyticsFunnelCompare.PREVIOUS.
        grain (GetAdsAnalyticsFunnelGrain | Unset):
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
        Response[Error | GetAdsAnalyticsFunnelResponse200]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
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
    range_: GetAdsAnalyticsFunnelRange | Unset = GetAdsAnalyticsFunnelRange.VALUE_1,
    from_: datetime.date | Unset = UNSET,
    to: datetime.date | Unset = UNSET,
    compare: GetAdsAnalyticsFunnelCompare | Unset = GetAdsAnalyticsFunnelCompare.PREVIOUS,
    grain: GetAdsAnalyticsFunnelGrain | Unset = UNSET,
    network: str | Unset = UNSET,
    connection: str | Unset = UNSET,
    campaign: str | Unset = UNSET,
    country: str | Unset = UNSET,
    device: str | Unset = UNSET,
    offering: str | Unset = UNSET,
    client_query: str | Unset = UNSET,
    currency: str | Unset = UNSET,
) -> Error | GetAdsAnalyticsFunnelResponse200 | None:
    """The funnel impression -> click -> conversion -> paid, and the customer's own measured outcomes
    beside the network's conversions (za-282).

     Over the same filters as the other analytics reads. Impressions, clicks and conversions are the
    networks' stored daily figures under every filter. `paid` is the sales (purchases and upgrades, not
    refunded in full) the customer's OWN source recorded (store, checkout, plugin, CRM or the events
    API); a sale recorded on more than one ad account counts once per organisation. `truth` puts, per ad
    account that has ever sent an outcome, the conversions the network counted beside the outcomes the
    customer's own source recorded on the same days (the kinds the account's tracking settings compare),
    the gap, and the latest daily tracking-truth check. An account that never sent an outcome has no
    truth (never zero): it is counted in `untracked_accounts` and left out of both sides. Outcomes carry
    no campaign, country, device or product/site: with any of those filters `attributable` is false,
    `not_split_by` names them, `truth` and the `paid` step are null. Gated on `ads.view` over the
    organisations the person can view; `org_id` narrows to that organisation and its client
    organisations. Outcomes are windowed on each ad account's own day, in the account's stored time zone
    (UTC when none is stored yet), the same days as the network's figures and the daily tracking-truth
    check. A person who may view no organisation is refused (404), never answered with an empty frame.
    Stored rows only, never a network call. Money is integer micros of the reporting `currency` at the
    current stored rate (`fx`).

    Args:
        org_id (UUID | Unset):
        range_ (GetAdsAnalyticsFunnelRange | Unset):  Default: GetAdsAnalyticsFunnelRange.VALUE_1.
        from_ (datetime.date | Unset):
        to (datetime.date | Unset):
        compare (GetAdsAnalyticsFunnelCompare | Unset):  Default:
            GetAdsAnalyticsFunnelCompare.PREVIOUS.
        grain (GetAdsAnalyticsFunnelGrain | Unset):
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
        Error | GetAdsAnalyticsFunnelResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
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
