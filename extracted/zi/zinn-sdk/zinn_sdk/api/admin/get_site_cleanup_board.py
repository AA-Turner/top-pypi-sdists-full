from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_site_cleanup_board_response_200 import GetSiteCleanupBoardResponse200
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/site-cleanup",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GetSiteCleanupBoardResponse200 | None:
    if response.status_code == 200:
        response_200 = GetSiteCleanupBoardResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | GetSiteCleanupBoardResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | GetSiteCleanupBoardResponse200]:
    """Abandoned-site clean-up — switch, named dry run, scheduled removals, deletions log (staff).

     s1014 L22 (`docs/1066` §8). `dry_run` names every org and site the sweep would reach if the switch
    went on now: an EXPIRED UNPAID trial's sites (P1-073: one warning e-mail at trial end, removal 7
    full days after that e-mail was SENT, sites and backups together, only while `trial_purge_live` is
    on; `trial_dry_run` counts the exact selection) and sites that never went live (`pending`/`failed`
    for 30+ days), each with the earliest removal date, which is never sooner than 14 days after the
    first warning. `scheduled` lists every OPEN clean-up of both engines (abandoned sites and ended
    subscriptions) with its derived removal date; `deletions` is the last 180 days of sites removed as
    `abandoned` or `dunning`. Requires `customer.view` through a staff org.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetSiteCleanupBoardResponse200]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | GetSiteCleanupBoardResponse200 | None:
    """Abandoned-site clean-up — switch, named dry run, scheduled removals, deletions log (staff).

     s1014 L22 (`docs/1066` §8). `dry_run` names every org and site the sweep would reach if the switch
    went on now: an EXPIRED UNPAID trial's sites (P1-073: one warning e-mail at trial end, removal 7
    full days after that e-mail was SENT, sites and backups together, only while `trial_purge_live` is
    on; `trial_dry_run` counts the exact selection) and sites that never went live (`pending`/`failed`
    for 30+ days), each with the earliest removal date, which is never sooner than 14 days after the
    first warning. `scheduled` lists every OPEN clean-up of both engines (abandoned sites and ended
    subscriptions) with its derived removal date; `deletions` is the last 180 days of sites removed as
    `abandoned` or `dunning`. Requires `customer.view` through a staff org.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetSiteCleanupBoardResponse200
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | GetSiteCleanupBoardResponse200]:
    """Abandoned-site clean-up — switch, named dry run, scheduled removals, deletions log (staff).

     s1014 L22 (`docs/1066` §8). `dry_run` names every org and site the sweep would reach if the switch
    went on now: an EXPIRED UNPAID trial's sites (P1-073: one warning e-mail at trial end, removal 7
    full days after that e-mail was SENT, sites and backups together, only while `trial_purge_live` is
    on; `trial_dry_run` counts the exact selection) and sites that never went live (`pending`/`failed`
    for 30+ days), each with the earliest removal date, which is never sooner than 14 days after the
    first warning. `scheduled` lists every OPEN clean-up of both engines (abandoned sites and ended
    subscriptions) with its derived removal date; `deletions` is the last 180 days of sites removed as
    `abandoned` or `dunning`. Requires `customer.view` through a staff org.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetSiteCleanupBoardResponse200]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | GetSiteCleanupBoardResponse200 | None:
    """Abandoned-site clean-up — switch, named dry run, scheduled removals, deletions log (staff).

     s1014 L22 (`docs/1066` §8). `dry_run` names every org and site the sweep would reach if the switch
    went on now: an EXPIRED UNPAID trial's sites (P1-073: one warning e-mail at trial end, removal 7
    full days after that e-mail was SENT, sites and backups together, only while `trial_purge_live` is
    on; `trial_dry_run` counts the exact selection) and sites that never went live (`pending`/`failed`
    for 30+ days), each with the earliest removal date, which is never sooner than 14 days after the
    first warning. `scheduled` lists every OPEN clean-up of both engines (abandoned sites and ended
    subscriptions) with its derived removal date; `deletions` is the last 180 days of sites removed as
    `abandoned` or `dunning`. Requires `customer.view` through a staff org.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetSiteCleanupBoardResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
