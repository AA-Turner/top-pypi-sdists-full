import datetime
from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.create_ads_analytics_narrative_body import CreateAdsAnalyticsNarrativeBody
from ...models.create_ads_analytics_narrative_compare import CreateAdsAnalyticsNarrativeCompare
from ...models.create_ads_analytics_narrative_grain import CreateAdsAnalyticsNarrativeGrain
from ...models.create_ads_analytics_narrative_range import CreateAdsAnalyticsNarrativeRange
from ...models.create_ads_analytics_narrative_response_200 import CreateAdsAnalyticsNarrativeResponse200
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: CreateAdsAnalyticsNarrativeBody | Unset = UNSET,
    range_: CreateAdsAnalyticsNarrativeRange | Unset = CreateAdsAnalyticsNarrativeRange.VALUE_1,
    from_: datetime.date | Unset = UNSET,
    to: datetime.date | Unset = UNSET,
    compare: CreateAdsAnalyticsNarrativeCompare | Unset = CreateAdsAnalyticsNarrativeCompare.PREVIOUS,
    grain: CreateAdsAnalyticsNarrativeGrain | Unset = UNSET,
    network: str | Unset = UNSET,
    connection: str | Unset = UNSET,
    campaign: str | Unset = UNSET,
    country: str | Unset = UNSET,
    device: str | Unset = UNSET,
    offering: str | Unset = UNSET,
    client_query: str | Unset = UNSET,
    currency: str | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    params: dict[str, Any] = {}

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
        "method": "post",
        "url": "/v1/ads/analytics/narrative",
        "params": params,
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> CreateAdsAnalyticsNarrativeResponse200 | Error | None:
    if response.status_code == 200:
        response_200 = CreateAdsAnalyticsNarrativeResponse200.from_dict(response.json())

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
) -> Response[CreateAdsAnalyticsNarrativeResponse200 | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: CreateAdsAnalyticsNarrativeBody | Unset = UNSET,
    range_: CreateAdsAnalyticsNarrativeRange | Unset = CreateAdsAnalyticsNarrativeRange.VALUE_1,
    from_: datetime.date | Unset = UNSET,
    to: datetime.date | Unset = UNSET,
    compare: CreateAdsAnalyticsNarrativeCompare | Unset = CreateAdsAnalyticsNarrativeCompare.PREVIOUS,
    grain: CreateAdsAnalyticsNarrativeGrain | Unset = UNSET,
    network: str | Unset = UNSET,
    connection: str | Unset = UNSET,
    campaign: str | Unset = UNSET,
    country: str | Unset = UNSET,
    device: str | Unset = UNSET,
    offering: str | Unset = UNSET,
    client_query: str | Unset = UNSET,
    currency: str | Unset = UNSET,
) -> Response[CreateAdsAnalyticsNarrativeResponse200 | Error]:
    """The selected period in plain words - what moved, why, and where the month is heading - with every
    figure checked (za-285).

     Gated on `ads.view` (none anywhere is a `404`, nothing spent); the paying organisation is ONE
    organisation (`org_id` in the body, the query or `X-Zinn-Org` when the caller holds several; two
    that differ are a `422` `orgRequired` with detail code `mismatch`), and the figures are that
    organisation's and its client organisations' only - the same filters as every analytics read, in the
    query. Written by Zinn® AI from numbered facts built from the stored figures: the period's totals
    against the comparison period, the campaigns whose spend moved most, the unusual days with the
    changes made in the days before them (by Zinn® Ads, by people on the account, by Google), the change
    counts and, when the period reaches this month, the month-end forecast against the spend ceiling.
    Every number in `text` must be a figure of a fact it cites (`cites`, `facts`), or the narrative is
    `withheld` and never shown. Cached per (organisation, scope, period, data hash): the same view over
    the same figures is read back (`cached: true`) and never paid for twice; any changed figure is a new
    hash, a new narrative, and the old one for that scope and period is retired. A percentage must carry
    its fact's direction (`fell 20%` against `+20%` is withheld), a percent word is a percentage, and no
    number - not a small count, not a word such as `doubled` - is shown unless a cited fact holds it.
    Other languages: ONE batched translation for the reader's `locale` (normalised to a language we
    ship, e.g. `ar-EG` is `ar`; any other value is answered in English and buys nothing) and the
    languages the organisation's people read, each re-checked against the same facts the same way (a
    translation that changed a figure, or added a direction or a number word the English lacks, is
    dropped and never bought again for that text; a language the check cannot read is never bought and
    is answered in English; translations take at most half of the hourly brake and are metered under
    `ads_narrative` on the PLATFORM's own scope, never the customer's included allowance, and only for
    an org in good standing); `locale` in the reply is the language `text` is in (`en` until a
    translation is held). A percentage whose direction cannot be read, or a rise/fall word against a
    cited money figure's own direction, is withheld. `status`: `empty` (no spend in the period or before
    it; no model is asked), `writing` (another request is writing it; ask again shortly), `written`,
    `withheld`, `refused` (no AI credit, or not in good standing - `failure` class `refused`, nothing
    spent) or `failed` (the AI provider failed - `failure` names the class; nothing charged; the next
    view tries again). Who pays is the one meter's decision: the organisation's own AI key, else its
    Zinn® AI credit; the model is the cheapest verified, priced one. `422` codes: `analyticsFilter`,
    `narrativeHourly` (60 billed calls - writes and translations, failed ones included - per
    organisation per hour), `orgRequired`.

    Args:
        range_ (CreateAdsAnalyticsNarrativeRange | Unset):  Default:
            CreateAdsAnalyticsNarrativeRange.VALUE_1.
        from_ (datetime.date | Unset):
        to (datetime.date | Unset):
        compare (CreateAdsAnalyticsNarrativeCompare | Unset):  Default:
            CreateAdsAnalyticsNarrativeCompare.PREVIOUS.
        grain (CreateAdsAnalyticsNarrativeGrain | Unset):
        network (str | Unset):
        connection (str | Unset):
        campaign (str | Unset):
        country (str | Unset):
        device (str | Unset):
        offering (str | Unset):
        client_query (str | Unset):
        currency (str | Unset):
        body (CreateAdsAnalyticsNarrativeBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CreateAdsAnalyticsNarrativeResponse200 | Error]
    """

    kwargs = _get_kwargs(
        body=body,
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
    body: CreateAdsAnalyticsNarrativeBody | Unset = UNSET,
    range_: CreateAdsAnalyticsNarrativeRange | Unset = CreateAdsAnalyticsNarrativeRange.VALUE_1,
    from_: datetime.date | Unset = UNSET,
    to: datetime.date | Unset = UNSET,
    compare: CreateAdsAnalyticsNarrativeCompare | Unset = CreateAdsAnalyticsNarrativeCompare.PREVIOUS,
    grain: CreateAdsAnalyticsNarrativeGrain | Unset = UNSET,
    network: str | Unset = UNSET,
    connection: str | Unset = UNSET,
    campaign: str | Unset = UNSET,
    country: str | Unset = UNSET,
    device: str | Unset = UNSET,
    offering: str | Unset = UNSET,
    client_query: str | Unset = UNSET,
    currency: str | Unset = UNSET,
) -> CreateAdsAnalyticsNarrativeResponse200 | Error | None:
    """The selected period in plain words - what moved, why, and where the month is heading - with every
    figure checked (za-285).

     Gated on `ads.view` (none anywhere is a `404`, nothing spent); the paying organisation is ONE
    organisation (`org_id` in the body, the query or `X-Zinn-Org` when the caller holds several; two
    that differ are a `422` `orgRequired` with detail code `mismatch`), and the figures are that
    organisation's and its client organisations' only - the same filters as every analytics read, in the
    query. Written by Zinn® AI from numbered facts built from the stored figures: the period's totals
    against the comparison period, the campaigns whose spend moved most, the unusual days with the
    changes made in the days before them (by Zinn® Ads, by people on the account, by Google), the change
    counts and, when the period reaches this month, the month-end forecast against the spend ceiling.
    Every number in `text` must be a figure of a fact it cites (`cites`, `facts`), or the narrative is
    `withheld` and never shown. Cached per (organisation, scope, period, data hash): the same view over
    the same figures is read back (`cached: true`) and never paid for twice; any changed figure is a new
    hash, a new narrative, and the old one for that scope and period is retired. A percentage must carry
    its fact's direction (`fell 20%` against `+20%` is withheld), a percent word is a percentage, and no
    number - not a small count, not a word such as `doubled` - is shown unless a cited fact holds it.
    Other languages: ONE batched translation for the reader's `locale` (normalised to a language we
    ship, e.g. `ar-EG` is `ar`; any other value is answered in English and buys nothing) and the
    languages the organisation's people read, each re-checked against the same facts the same way (a
    translation that changed a figure, or added a direction or a number word the English lacks, is
    dropped and never bought again for that text; a language the check cannot read is never bought and
    is answered in English; translations take at most half of the hourly brake and are metered under
    `ads_narrative` on the PLATFORM's own scope, never the customer's included allowance, and only for
    an org in good standing); `locale` in the reply is the language `text` is in (`en` until a
    translation is held). A percentage whose direction cannot be read, or a rise/fall word against a
    cited money figure's own direction, is withheld. `status`: `empty` (no spend in the period or before
    it; no model is asked), `writing` (another request is writing it; ask again shortly), `written`,
    `withheld`, `refused` (no AI credit, or not in good standing - `failure` class `refused`, nothing
    spent) or `failed` (the AI provider failed - `failure` names the class; nothing charged; the next
    view tries again). Who pays is the one meter's decision: the organisation's own AI key, else its
    Zinn® AI credit; the model is the cheapest verified, priced one. `422` codes: `analyticsFilter`,
    `narrativeHourly` (60 billed calls - writes and translations, failed ones included - per
    organisation per hour), `orgRequired`.

    Args:
        range_ (CreateAdsAnalyticsNarrativeRange | Unset):  Default:
            CreateAdsAnalyticsNarrativeRange.VALUE_1.
        from_ (datetime.date | Unset):
        to (datetime.date | Unset):
        compare (CreateAdsAnalyticsNarrativeCompare | Unset):  Default:
            CreateAdsAnalyticsNarrativeCompare.PREVIOUS.
        grain (CreateAdsAnalyticsNarrativeGrain | Unset):
        network (str | Unset):
        connection (str | Unset):
        campaign (str | Unset):
        country (str | Unset):
        device (str | Unset):
        offering (str | Unset):
        client_query (str | Unset):
        currency (str | Unset):
        body (CreateAdsAnalyticsNarrativeBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CreateAdsAnalyticsNarrativeResponse200 | Error
    """

    return sync_detailed(
        client=client,
        body=body,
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
    body: CreateAdsAnalyticsNarrativeBody | Unset = UNSET,
    range_: CreateAdsAnalyticsNarrativeRange | Unset = CreateAdsAnalyticsNarrativeRange.VALUE_1,
    from_: datetime.date | Unset = UNSET,
    to: datetime.date | Unset = UNSET,
    compare: CreateAdsAnalyticsNarrativeCompare | Unset = CreateAdsAnalyticsNarrativeCompare.PREVIOUS,
    grain: CreateAdsAnalyticsNarrativeGrain | Unset = UNSET,
    network: str | Unset = UNSET,
    connection: str | Unset = UNSET,
    campaign: str | Unset = UNSET,
    country: str | Unset = UNSET,
    device: str | Unset = UNSET,
    offering: str | Unset = UNSET,
    client_query: str | Unset = UNSET,
    currency: str | Unset = UNSET,
) -> Response[CreateAdsAnalyticsNarrativeResponse200 | Error]:
    """The selected period in plain words - what moved, why, and where the month is heading - with every
    figure checked (za-285).

     Gated on `ads.view` (none anywhere is a `404`, nothing spent); the paying organisation is ONE
    organisation (`org_id` in the body, the query or `X-Zinn-Org` when the caller holds several; two
    that differ are a `422` `orgRequired` with detail code `mismatch`), and the figures are that
    organisation's and its client organisations' only - the same filters as every analytics read, in the
    query. Written by Zinn® AI from numbered facts built from the stored figures: the period's totals
    against the comparison period, the campaigns whose spend moved most, the unusual days with the
    changes made in the days before them (by Zinn® Ads, by people on the account, by Google), the change
    counts and, when the period reaches this month, the month-end forecast against the spend ceiling.
    Every number in `text` must be a figure of a fact it cites (`cites`, `facts`), or the narrative is
    `withheld` and never shown. Cached per (organisation, scope, period, data hash): the same view over
    the same figures is read back (`cached: true`) and never paid for twice; any changed figure is a new
    hash, a new narrative, and the old one for that scope and period is retired. A percentage must carry
    its fact's direction (`fell 20%` against `+20%` is withheld), a percent word is a percentage, and no
    number - not a small count, not a word such as `doubled` - is shown unless a cited fact holds it.
    Other languages: ONE batched translation for the reader's `locale` (normalised to a language we
    ship, e.g. `ar-EG` is `ar`; any other value is answered in English and buys nothing) and the
    languages the organisation's people read, each re-checked against the same facts the same way (a
    translation that changed a figure, or added a direction or a number word the English lacks, is
    dropped and never bought again for that text; a language the check cannot read is never bought and
    is answered in English; translations take at most half of the hourly brake and are metered under
    `ads_narrative` on the PLATFORM's own scope, never the customer's included allowance, and only for
    an org in good standing); `locale` in the reply is the language `text` is in (`en` until a
    translation is held). A percentage whose direction cannot be read, or a rise/fall word against a
    cited money figure's own direction, is withheld. `status`: `empty` (no spend in the period or before
    it; no model is asked), `writing` (another request is writing it; ask again shortly), `written`,
    `withheld`, `refused` (no AI credit, or not in good standing - `failure` class `refused`, nothing
    spent) or `failed` (the AI provider failed - `failure` names the class; nothing charged; the next
    view tries again). Who pays is the one meter's decision: the organisation's own AI key, else its
    Zinn® AI credit; the model is the cheapest verified, priced one. `422` codes: `analyticsFilter`,
    `narrativeHourly` (60 billed calls - writes and translations, failed ones included - per
    organisation per hour), `orgRequired`.

    Args:
        range_ (CreateAdsAnalyticsNarrativeRange | Unset):  Default:
            CreateAdsAnalyticsNarrativeRange.VALUE_1.
        from_ (datetime.date | Unset):
        to (datetime.date | Unset):
        compare (CreateAdsAnalyticsNarrativeCompare | Unset):  Default:
            CreateAdsAnalyticsNarrativeCompare.PREVIOUS.
        grain (CreateAdsAnalyticsNarrativeGrain | Unset):
        network (str | Unset):
        connection (str | Unset):
        campaign (str | Unset):
        country (str | Unset):
        device (str | Unset):
        offering (str | Unset):
        client_query (str | Unset):
        currency (str | Unset):
        body (CreateAdsAnalyticsNarrativeBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CreateAdsAnalyticsNarrativeResponse200 | Error]
    """

    kwargs = _get_kwargs(
        body=body,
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
    body: CreateAdsAnalyticsNarrativeBody | Unset = UNSET,
    range_: CreateAdsAnalyticsNarrativeRange | Unset = CreateAdsAnalyticsNarrativeRange.VALUE_1,
    from_: datetime.date | Unset = UNSET,
    to: datetime.date | Unset = UNSET,
    compare: CreateAdsAnalyticsNarrativeCompare | Unset = CreateAdsAnalyticsNarrativeCompare.PREVIOUS,
    grain: CreateAdsAnalyticsNarrativeGrain | Unset = UNSET,
    network: str | Unset = UNSET,
    connection: str | Unset = UNSET,
    campaign: str | Unset = UNSET,
    country: str | Unset = UNSET,
    device: str | Unset = UNSET,
    offering: str | Unset = UNSET,
    client_query: str | Unset = UNSET,
    currency: str | Unset = UNSET,
) -> CreateAdsAnalyticsNarrativeResponse200 | Error | None:
    """The selected period in plain words - what moved, why, and where the month is heading - with every
    figure checked (za-285).

     Gated on `ads.view` (none anywhere is a `404`, nothing spent); the paying organisation is ONE
    organisation (`org_id` in the body, the query or `X-Zinn-Org` when the caller holds several; two
    that differ are a `422` `orgRequired` with detail code `mismatch`), and the figures are that
    organisation's and its client organisations' only - the same filters as every analytics read, in the
    query. Written by Zinn® AI from numbered facts built from the stored figures: the period's totals
    against the comparison period, the campaigns whose spend moved most, the unusual days with the
    changes made in the days before them (by Zinn® Ads, by people on the account, by Google), the change
    counts and, when the period reaches this month, the month-end forecast against the spend ceiling.
    Every number in `text` must be a figure of a fact it cites (`cites`, `facts`), or the narrative is
    `withheld` and never shown. Cached per (organisation, scope, period, data hash): the same view over
    the same figures is read back (`cached: true`) and never paid for twice; any changed figure is a new
    hash, a new narrative, and the old one for that scope and period is retired. A percentage must carry
    its fact's direction (`fell 20%` against `+20%` is withheld), a percent word is a percentage, and no
    number - not a small count, not a word such as `doubled` - is shown unless a cited fact holds it.
    Other languages: ONE batched translation for the reader's `locale` (normalised to a language we
    ship, e.g. `ar-EG` is `ar`; any other value is answered in English and buys nothing) and the
    languages the organisation's people read, each re-checked against the same facts the same way (a
    translation that changed a figure, or added a direction or a number word the English lacks, is
    dropped and never bought again for that text; a language the check cannot read is never bought and
    is answered in English; translations take at most half of the hourly brake and are metered under
    `ads_narrative` on the PLATFORM's own scope, never the customer's included allowance, and only for
    an org in good standing); `locale` in the reply is the language `text` is in (`en` until a
    translation is held). A percentage whose direction cannot be read, or a rise/fall word against a
    cited money figure's own direction, is withheld. `status`: `empty` (no spend in the period or before
    it; no model is asked), `writing` (another request is writing it; ask again shortly), `written`,
    `withheld`, `refused` (no AI credit, or not in good standing - `failure` class `refused`, nothing
    spent) or `failed` (the AI provider failed - `failure` names the class; nothing charged; the next
    view tries again). Who pays is the one meter's decision: the organisation's own AI key, else its
    Zinn® AI credit; the model is the cheapest verified, priced one. `422` codes: `analyticsFilter`,
    `narrativeHourly` (60 billed calls - writes and translations, failed ones included - per
    organisation per hour), `orgRequired`.

    Args:
        range_ (CreateAdsAnalyticsNarrativeRange | Unset):  Default:
            CreateAdsAnalyticsNarrativeRange.VALUE_1.
        from_ (datetime.date | Unset):
        to (datetime.date | Unset):
        compare (CreateAdsAnalyticsNarrativeCompare | Unset):  Default:
            CreateAdsAnalyticsNarrativeCompare.PREVIOUS.
        grain (CreateAdsAnalyticsNarrativeGrain | Unset):
        network (str | Unset):
        connection (str | Unset):
        campaign (str | Unset):
        country (str | Unset):
        device (str | Unset):
        offering (str | Unset):
        client_query (str | Unset):
        currency (str | Unset):
        body (CreateAdsAnalyticsNarrativeBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CreateAdsAnalyticsNarrativeResponse200 | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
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
