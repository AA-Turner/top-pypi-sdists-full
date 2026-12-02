from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_ask import AdsAsk
from ...models.create_ads_ask_body import CreateAdsAskBody
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: CreateAdsAskBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/asks",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AdsAsk | Error | None:
    if response.status_code == 201:
        response_201 = AdsAsk.from_dict(response.json())

        return response_201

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[AdsAsk | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: CreateAdsAskBody,
) -> Response[AdsAsk | Error]:
    """Ask a plain question about the organisation's own ads; the answer is checked figure by figure
    against cited facts (za-N7).

     Gated on `ads.view` in ONE organisation (`org_id` in the body or `X-Zinn-Org` when the caller holds
    several). Interactive: one Zinn® AI call in the request, no job queue. The facts are read ONLY from
    the organisation's own synced figures (account totals, spend per day for up to 31 recent days,
    campaigns ranked by spend, Google keywords and search terms that spend with no conversion, open
    findings, changes waiting). `status`: `answered` (every number in `answer` appears in a fact it
    cites — ids in `cites`, figures in `facts`), `facts_only` (the written answer failed that check and
    is withheld; the cited facts are the answer), `refused` (no AI credit, or the organisation is not in
    good standing — `error.failure` class `refused`, nothing was spent) or `failed` (the AI provider
    failed — `error.failure` names the class: outage with its status page, a customer key problem, or
    ours). Who pays is the one meter's decision: the organisation's own AI key, else its Zinn® AI
    credit. At most ONE `fix` is offered, built from a fact (never by the model): `pause_campaign` or
    `pause_keyword` for a Google campaign or keyword that spends with no conversion. `focus_day`
    (za-285, "Ask your ads" from a chart point on /ads/analytics): the day the person clicked; that
    day's spend per account is always a fact, however far back inside `days`. `422` codes: `askQuestion`
    (1 to 500 characters), `askDays` (1 to 90), `askNoAccounts`, `askHourly` (60 asks per organisation
    per hour), `askFocusDay` (`focus_day` not a date inside the last `days` days). `404` for a
    `connection_id` that is not the organisation's.

    Args:
        body (CreateAdsAskBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsAsk | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: CreateAdsAskBody,
) -> AdsAsk | Error | None:
    """Ask a plain question about the organisation's own ads; the answer is checked figure by figure
    against cited facts (za-N7).

     Gated on `ads.view` in ONE organisation (`org_id` in the body or `X-Zinn-Org` when the caller holds
    several). Interactive: one Zinn® AI call in the request, no job queue. The facts are read ONLY from
    the organisation's own synced figures (account totals, spend per day for up to 31 recent days,
    campaigns ranked by spend, Google keywords and search terms that spend with no conversion, open
    findings, changes waiting). `status`: `answered` (every number in `answer` appears in a fact it
    cites — ids in `cites`, figures in `facts`), `facts_only` (the written answer failed that check and
    is withheld; the cited facts are the answer), `refused` (no AI credit, or the organisation is not in
    good standing — `error.failure` class `refused`, nothing was spent) or `failed` (the AI provider
    failed — `error.failure` names the class: outage with its status page, a customer key problem, or
    ours). Who pays is the one meter's decision: the organisation's own AI key, else its Zinn® AI
    credit. At most ONE `fix` is offered, built from a fact (never by the model): `pause_campaign` or
    `pause_keyword` for a Google campaign or keyword that spends with no conversion. `focus_day`
    (za-285, "Ask your ads" from a chart point on /ads/analytics): the day the person clicked; that
    day's spend per account is always a fact, however far back inside `days`. `422` codes: `askQuestion`
    (1 to 500 characters), `askDays` (1 to 90), `askNoAccounts`, `askHourly` (60 asks per organisation
    per hour), `askFocusDay` (`focus_day` not a date inside the last `days` days). `404` for a
    `connection_id` that is not the organisation's.

    Args:
        body (CreateAdsAskBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsAsk | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: CreateAdsAskBody,
) -> Response[AdsAsk | Error]:
    """Ask a plain question about the organisation's own ads; the answer is checked figure by figure
    against cited facts (za-N7).

     Gated on `ads.view` in ONE organisation (`org_id` in the body or `X-Zinn-Org` when the caller holds
    several). Interactive: one Zinn® AI call in the request, no job queue. The facts are read ONLY from
    the organisation's own synced figures (account totals, spend per day for up to 31 recent days,
    campaigns ranked by spend, Google keywords and search terms that spend with no conversion, open
    findings, changes waiting). `status`: `answered` (every number in `answer` appears in a fact it
    cites — ids in `cites`, figures in `facts`), `facts_only` (the written answer failed that check and
    is withheld; the cited facts are the answer), `refused` (no AI credit, or the organisation is not in
    good standing — `error.failure` class `refused`, nothing was spent) or `failed` (the AI provider
    failed — `error.failure` names the class: outage with its status page, a customer key problem, or
    ours). Who pays is the one meter's decision: the organisation's own AI key, else its Zinn® AI
    credit. At most ONE `fix` is offered, built from a fact (never by the model): `pause_campaign` or
    `pause_keyword` for a Google campaign or keyword that spends with no conversion. `focus_day`
    (za-285, "Ask your ads" from a chart point on /ads/analytics): the day the person clicked; that
    day's spend per account is always a fact, however far back inside `days`. `422` codes: `askQuestion`
    (1 to 500 characters), `askDays` (1 to 90), `askNoAccounts`, `askHourly` (60 asks per organisation
    per hour), `askFocusDay` (`focus_day` not a date inside the last `days` days). `404` for a
    `connection_id` that is not the organisation's.

    Args:
        body (CreateAdsAskBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsAsk | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: CreateAdsAskBody,
) -> AdsAsk | Error | None:
    """Ask a plain question about the organisation's own ads; the answer is checked figure by figure
    against cited facts (za-N7).

     Gated on `ads.view` in ONE organisation (`org_id` in the body or `X-Zinn-Org` when the caller holds
    several). Interactive: one Zinn® AI call in the request, no job queue. The facts are read ONLY from
    the organisation's own synced figures (account totals, spend per day for up to 31 recent days,
    campaigns ranked by spend, Google keywords and search terms that spend with no conversion, open
    findings, changes waiting). `status`: `answered` (every number in `answer` appears in a fact it
    cites — ids in `cites`, figures in `facts`), `facts_only` (the written answer failed that check and
    is withheld; the cited facts are the answer), `refused` (no AI credit, or the organisation is not in
    good standing — `error.failure` class `refused`, nothing was spent) or `failed` (the AI provider
    failed — `error.failure` names the class: outage with its status page, a customer key problem, or
    ours). Who pays is the one meter's decision: the organisation's own AI key, else its Zinn® AI
    credit. At most ONE `fix` is offered, built from a fact (never by the model): `pause_campaign` or
    `pause_keyword` for a Google campaign or keyword that spends with no conversion. `focus_day`
    (za-285, "Ask your ads" from a chart point on /ads/analytics): the day the person clicked; that
    day's spend per account is always a fact, however far back inside `days`. `422` codes: `askQuestion`
    (1 to 500 characters), `askDays` (1 to 90), `askNoAccounts`, `askHourly` (60 asks per organisation
    per hour), `askFocusDay` (`focus_day` not a date inside the last `days` days). `404` for a
    `connection_id` that is not the organisation's.

    Args:
        body (CreateAdsAskBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsAsk | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
