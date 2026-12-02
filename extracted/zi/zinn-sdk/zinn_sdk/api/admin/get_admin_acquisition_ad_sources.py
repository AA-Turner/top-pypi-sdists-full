import datetime
from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ad_sources_report import AdSourcesReport
from ...models.error import Error
from ...models.get_admin_acquisition_ad_sources_include_tests import GetAdminAcquisitionAdSourcesIncludeTests
from ...models.get_admin_acquisition_ad_sources_touch import GetAdminAcquisitionAdSourcesTouch
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    since: datetime.date | Unset = UNSET,
    until: datetime.date | Unset = UNSET,
    touch: GetAdminAcquisitionAdSourcesTouch | Unset = GetAdminAcquisitionAdSourcesTouch.LAST,
    source: str | Unset = UNSET,
    include_tests: GetAdminAcquisitionAdSourcesIncludeTests | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_since: str | Unset = UNSET
    if not isinstance(since, Unset):
        json_since = since.isoformat()
    params["since"] = json_since

    json_until: str | Unset = UNSET
    if not isinstance(until, Unset):
        json_until = until.isoformat()
    params["until"] = json_until

    json_touch: str | Unset = UNSET
    if not isinstance(touch, Unset):
        json_touch = touch.value

    params["touch"] = json_touch

    params["source"] = source

    json_include_tests: str | Unset = UNSET
    if not isinstance(include_tests, Unset):
        json_include_tests = include_tests.value

    params["include_tests"] = json_include_tests

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/acquisition/ad-sources",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdSourcesReport | Error | None:
    if response.status_code == 200:
        response_200 = AdSourcesReport.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AdSourcesReport | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    since: datetime.date | Unset = UNSET,
    until: datetime.date | Unset = UNSET,
    touch: GetAdminAcquisitionAdSourcesTouch | Unset = GetAdminAcquisitionAdSourcesTouch.LAST,
    source: str | Unset = UNSET,
    include_tests: GetAdminAcquisitionAdSourcesIncludeTests | Unset = UNSET,
) -> Response[AdSourcesReport | Error]:
    """Paid ad sources — sign-ups, trials, paid customers and MRR by source, campaign and placement.

     BHWTRACK (docs/21 §1a). One row per `utm_source` / `utm_medium` / `utm_campaign` / `utm_content` of
    each account's `touch` (`last` by default: the campaign that brought the account back to sign up;
    `first`: what introduced it), plus per-source totals. Sign-ups are root customer accounts created in
    the window; trials are trials started in the window; `paid` is accounts whose FIRST paid invoice
    (not refunded) fell in the window; `new_mrr_usd_minor` is the monthly-normalised recurring revenue
    of accounts that became paying in the window (a plan change of an existing customer is not new);
    `current_mrr_usd_minor` is read from the latest month-end snapshot (`mrr_month`). Money is integer
    USD minor units; rates are basis points. A configured source's link with no `utm_content` is
    credited to its default placement (`configured`). A touch with no `utm_source` is `(not tagged)`.
    Our own and test organisations are left out unless `include_tests=1`. Requires staff +
    `analytics.view`.

    Args:
        since (datetime.date | Unset):
        until (datetime.date | Unset):
        touch (GetAdminAcquisitionAdSourcesTouch | Unset):  Default:
            GetAdminAcquisitionAdSourcesTouch.LAST.
        source (str | Unset):
        include_tests (GetAdminAcquisitionAdSourcesIncludeTests | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdSourcesReport | Error]
    """

    kwargs = _get_kwargs(
        since=since,
        until=until,
        touch=touch,
        source=source,
        include_tests=include_tests,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    since: datetime.date | Unset = UNSET,
    until: datetime.date | Unset = UNSET,
    touch: GetAdminAcquisitionAdSourcesTouch | Unset = GetAdminAcquisitionAdSourcesTouch.LAST,
    source: str | Unset = UNSET,
    include_tests: GetAdminAcquisitionAdSourcesIncludeTests | Unset = UNSET,
) -> AdSourcesReport | Error | None:
    """Paid ad sources — sign-ups, trials, paid customers and MRR by source, campaign and placement.

     BHWTRACK (docs/21 §1a). One row per `utm_source` / `utm_medium` / `utm_campaign` / `utm_content` of
    each account's `touch` (`last` by default: the campaign that brought the account back to sign up;
    `first`: what introduced it), plus per-source totals. Sign-ups are root customer accounts created in
    the window; trials are trials started in the window; `paid` is accounts whose FIRST paid invoice
    (not refunded) fell in the window; `new_mrr_usd_minor` is the monthly-normalised recurring revenue
    of accounts that became paying in the window (a plan change of an existing customer is not new);
    `current_mrr_usd_minor` is read from the latest month-end snapshot (`mrr_month`). Money is integer
    USD minor units; rates are basis points. A configured source's link with no `utm_content` is
    credited to its default placement (`configured`). A touch with no `utm_source` is `(not tagged)`.
    Our own and test organisations are left out unless `include_tests=1`. Requires staff +
    `analytics.view`.

    Args:
        since (datetime.date | Unset):
        until (datetime.date | Unset):
        touch (GetAdminAcquisitionAdSourcesTouch | Unset):  Default:
            GetAdminAcquisitionAdSourcesTouch.LAST.
        source (str | Unset):
        include_tests (GetAdminAcquisitionAdSourcesIncludeTests | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdSourcesReport | Error
    """

    return sync_detailed(
        client=client,
        since=since,
        until=until,
        touch=touch,
        source=source,
        include_tests=include_tests,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    since: datetime.date | Unset = UNSET,
    until: datetime.date | Unset = UNSET,
    touch: GetAdminAcquisitionAdSourcesTouch | Unset = GetAdminAcquisitionAdSourcesTouch.LAST,
    source: str | Unset = UNSET,
    include_tests: GetAdminAcquisitionAdSourcesIncludeTests | Unset = UNSET,
) -> Response[AdSourcesReport | Error]:
    """Paid ad sources — sign-ups, trials, paid customers and MRR by source, campaign and placement.

     BHWTRACK (docs/21 §1a). One row per `utm_source` / `utm_medium` / `utm_campaign` / `utm_content` of
    each account's `touch` (`last` by default: the campaign that brought the account back to sign up;
    `first`: what introduced it), plus per-source totals. Sign-ups are root customer accounts created in
    the window; trials are trials started in the window; `paid` is accounts whose FIRST paid invoice
    (not refunded) fell in the window; `new_mrr_usd_minor` is the monthly-normalised recurring revenue
    of accounts that became paying in the window (a plan change of an existing customer is not new);
    `current_mrr_usd_minor` is read from the latest month-end snapshot (`mrr_month`). Money is integer
    USD minor units; rates are basis points. A configured source's link with no `utm_content` is
    credited to its default placement (`configured`). A touch with no `utm_source` is `(not tagged)`.
    Our own and test organisations are left out unless `include_tests=1`. Requires staff +
    `analytics.view`.

    Args:
        since (datetime.date | Unset):
        until (datetime.date | Unset):
        touch (GetAdminAcquisitionAdSourcesTouch | Unset):  Default:
            GetAdminAcquisitionAdSourcesTouch.LAST.
        source (str | Unset):
        include_tests (GetAdminAcquisitionAdSourcesIncludeTests | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdSourcesReport | Error]
    """

    kwargs = _get_kwargs(
        since=since,
        until=until,
        touch=touch,
        source=source,
        include_tests=include_tests,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    since: datetime.date | Unset = UNSET,
    until: datetime.date | Unset = UNSET,
    touch: GetAdminAcquisitionAdSourcesTouch | Unset = GetAdminAcquisitionAdSourcesTouch.LAST,
    source: str | Unset = UNSET,
    include_tests: GetAdminAcquisitionAdSourcesIncludeTests | Unset = UNSET,
) -> AdSourcesReport | Error | None:
    """Paid ad sources — sign-ups, trials, paid customers and MRR by source, campaign and placement.

     BHWTRACK (docs/21 §1a). One row per `utm_source` / `utm_medium` / `utm_campaign` / `utm_content` of
    each account's `touch` (`last` by default: the campaign that brought the account back to sign up;
    `first`: what introduced it), plus per-source totals. Sign-ups are root customer accounts created in
    the window; trials are trials started in the window; `paid` is accounts whose FIRST paid invoice
    (not refunded) fell in the window; `new_mrr_usd_minor` is the monthly-normalised recurring revenue
    of accounts that became paying in the window (a plan change of an existing customer is not new);
    `current_mrr_usd_minor` is read from the latest month-end snapshot (`mrr_month`). Money is integer
    USD minor units; rates are basis points. A configured source's link with no `utm_content` is
    credited to its default placement (`configured`). A touch with no `utm_source` is `(not tagged)`.
    Our own and test organisations are left out unless `include_tests=1`. Requires staff +
    `analytics.view`.

    Args:
        since (datetime.date | Unset):
        until (datetime.date | Unset):
        touch (GetAdminAcquisitionAdSourcesTouch | Unset):  Default:
            GetAdminAcquisitionAdSourcesTouch.LAST.
        source (str | Unset):
        include_tests (GetAdminAcquisitionAdSourcesIncludeTests | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdSourcesReport | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            since=since,
            until=until,
            touch=touch,
            source=source,
            include_tests=include_tests,
        )
    ).parsed
