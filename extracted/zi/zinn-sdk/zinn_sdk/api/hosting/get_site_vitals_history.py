from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_vitals_history import SiteVitalsHistory
from ...types import UNSET, Response, Unset


def _get_kwargs(
    site_id: UUID,
    *,
    days: int | Unset = 90,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["days"] = days

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/vitals/history".format(
            site_id=quote(str(site_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteVitalsHistory | None:
    if response.status_code == 200:
        response_200 = SiteVitalsHistory.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteVitalsHistory]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    days: int | Unset = 90,
) -> Response[Error | SiteVitalsHistory]:
    """Get a site's speed history and change timeline.

     How the site's speed has moved over time, **and what changed on the site**, on one axis — so a
    customer can see that activating a plugin cost them 0.4 s rather than having to remember it.

    **This is the consumer that was missing.** Vitals rows have been kept since #626 with a comment
    saying they exist "so the Performance tab can show a trend"; nothing ever read them, there was no
    time-series endpoint, and there was no charting library in the repo. The trend was being stored
    correctly, for weeks, for nobody.

    **Two producers, one axis.** `points` are Lighthouse measurements taken off the request path by a
    scheduled sweep. `events` are what the site reported about itself over a signed webhook (plugin
    activated, core updated, theme switched, PHP version changed), merged with its successful deploys.
    Events carry the time they happened **on the site**, so a webhook delivered late still lands beside
    the score it explains.

    **`score_delta` is computed here.** Two clients subtracting two nullable columns is two chances to
    render `-87` for "we did not measure the earlier one".

    ⚠️ **Cadence.** The sweep measures a fixed number of sites per hour, so on a large estate a site's
    points can be days apart. A site that reports a change is moved to the front of the next sweep,
    which is why the timeline — not the sweep — is the primary signal for attributing a regression
    (docs/85 §4.2).

    RLS-scoped to a site the caller can view (`sites.view`); an out-of-scope or unknown id is a `404`
    alike, exactly like `getSite`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        days (int | Unset):  Default: 90.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteVitalsHistory]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        days=days,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    days: int | Unset = 90,
) -> Error | SiteVitalsHistory | None:
    """Get a site's speed history and change timeline.

     How the site's speed has moved over time, **and what changed on the site**, on one axis — so a
    customer can see that activating a plugin cost them 0.4 s rather than having to remember it.

    **This is the consumer that was missing.** Vitals rows have been kept since #626 with a comment
    saying they exist "so the Performance tab can show a trend"; nothing ever read them, there was no
    time-series endpoint, and there was no charting library in the repo. The trend was being stored
    correctly, for weeks, for nobody.

    **Two producers, one axis.** `points` are Lighthouse measurements taken off the request path by a
    scheduled sweep. `events` are what the site reported about itself over a signed webhook (plugin
    activated, core updated, theme switched, PHP version changed), merged with its successful deploys.
    Events carry the time they happened **on the site**, so a webhook delivered late still lands beside
    the score it explains.

    **`score_delta` is computed here.** Two clients subtracting two nullable columns is two chances to
    render `-87` for "we did not measure the earlier one".

    ⚠️ **Cadence.** The sweep measures a fixed number of sites per hour, so on a large estate a site's
    points can be days apart. A site that reports a change is moved to the front of the next sweep,
    which is why the timeline — not the sweep — is the primary signal for attributing a regression
    (docs/85 §4.2).

    RLS-scoped to a site the caller can view (`sites.view`); an out-of-scope or unknown id is a `404`
    alike, exactly like `getSite`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        days (int | Unset):  Default: 90.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteVitalsHistory
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
        days=days,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    days: int | Unset = 90,
) -> Response[Error | SiteVitalsHistory]:
    """Get a site's speed history and change timeline.

     How the site's speed has moved over time, **and what changed on the site**, on one axis — so a
    customer can see that activating a plugin cost them 0.4 s rather than having to remember it.

    **This is the consumer that was missing.** Vitals rows have been kept since #626 with a comment
    saying they exist "so the Performance tab can show a trend"; nothing ever read them, there was no
    time-series endpoint, and there was no charting library in the repo. The trend was being stored
    correctly, for weeks, for nobody.

    **Two producers, one axis.** `points` are Lighthouse measurements taken off the request path by a
    scheduled sweep. `events` are what the site reported about itself over a signed webhook (plugin
    activated, core updated, theme switched, PHP version changed), merged with its successful deploys.
    Events carry the time they happened **on the site**, so a webhook delivered late still lands beside
    the score it explains.

    **`score_delta` is computed here.** Two clients subtracting two nullable columns is two chances to
    render `-87` for "we did not measure the earlier one".

    ⚠️ **Cadence.** The sweep measures a fixed number of sites per hour, so on a large estate a site's
    points can be days apart. A site that reports a change is moved to the front of the next sweep,
    which is why the timeline — not the sweep — is the primary signal for attributing a regression
    (docs/85 §4.2).

    RLS-scoped to a site the caller can view (`sites.view`); an out-of-scope or unknown id is a `404`
    alike, exactly like `getSite`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        days (int | Unset):  Default: 90.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteVitalsHistory]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        days=days,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    days: int | Unset = 90,
) -> Error | SiteVitalsHistory | None:
    """Get a site's speed history and change timeline.

     How the site's speed has moved over time, **and what changed on the site**, on one axis — so a
    customer can see that activating a plugin cost them 0.4 s rather than having to remember it.

    **This is the consumer that was missing.** Vitals rows have been kept since #626 with a comment
    saying they exist "so the Performance tab can show a trend"; nothing ever read them, there was no
    time-series endpoint, and there was no charting library in the repo. The trend was being stored
    correctly, for weeks, for nobody.

    **Two producers, one axis.** `points` are Lighthouse measurements taken off the request path by a
    scheduled sweep. `events` are what the site reported about itself over a signed webhook (plugin
    activated, core updated, theme switched, PHP version changed), merged with its successful deploys.
    Events carry the time they happened **on the site**, so a webhook delivered late still lands beside
    the score it explains.

    **`score_delta` is computed here.** Two clients subtracting two nullable columns is two chances to
    render `-87` for "we did not measure the earlier one".

    ⚠️ **Cadence.** The sweep measures a fixed number of sites per hour, so on a large estate a site's
    points can be days apart. A site that reports a change is moved to the front of the next sweep,
    which is why the timeline — not the sweep — is the primary signal for attributing a regression
    (docs/85 §4.2).

    RLS-scoped to a site the caller can view (`sites.view`); an out-of-scope or unknown id is a `404`
    alike, exactly like `getSite`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        days (int | Unset):  Default: 90.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteVitalsHistory
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            days=days,
        )
    ).parsed
