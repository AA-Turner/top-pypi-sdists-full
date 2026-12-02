from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.run_site_word_press_cron_event_body import RunSiteWordPressCronEventBody
from ...models.site_word_press_cron_event_list import SiteWordPressCronEventList
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: RunSiteWordPressCronEventBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/wordpress/cron".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteWordPressCronEventList | None:
    if response.status_code == 200:
        response_200 = SiteWordPressCronEventList.from_dict(response.json())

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteWordPressCronEventList]:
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
    body: RunSiteWordPressCronEventBody,
) -> Response[Error | SiteWordPressCronEventList]:
    """Run one scheduled task now.

     Runs a single named task immediately and returns the queue as it then reads.

    ⛔ The hook is **confirmed to exist before it is run**. Running an unknown hook fails with the
    scheduler's own words, which we would surface as "we could not run it" — true, unactionable, and
    indistinguishable from a real failure. Naming it back is the difference, so a hook that has since
    disappeared is a refusal that says so.

    ⛔ This addresses **one named hook**, never "everything currently due". A button labelled with one
    task's name must not have the blast radius of the whole queue.

    Refused where `wp_cron` is `false`. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (RunSiteWordPressCronEventBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteWordPressCronEventList]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: RunSiteWordPressCronEventBody,
) -> Error | SiteWordPressCronEventList | None:
    """Run one scheduled task now.

     Runs a single named task immediately and returns the queue as it then reads.

    ⛔ The hook is **confirmed to exist before it is run**. Running an unknown hook fails with the
    scheduler's own words, which we would surface as "we could not run it" — true, unactionable, and
    indistinguishable from a real failure. Naming it back is the difference, so a hook that has since
    disappeared is a refusal that says so.

    ⛔ This addresses **one named hook**, never "everything currently due". A button labelled with one
    task's name must not have the blast radius of the whole queue.

    Refused where `wp_cron` is `false`. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (RunSiteWordPressCronEventBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteWordPressCronEventList
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: RunSiteWordPressCronEventBody,
) -> Response[Error | SiteWordPressCronEventList]:
    """Run one scheduled task now.

     Runs a single named task immediately and returns the queue as it then reads.

    ⛔ The hook is **confirmed to exist before it is run**. Running an unknown hook fails with the
    scheduler's own words, which we would surface as "we could not run it" — true, unactionable, and
    indistinguishable from a real failure. Naming it back is the difference, so a hook that has since
    disappeared is a refusal that says so.

    ⛔ This addresses **one named hook**, never "everything currently due". A button labelled with one
    task's name must not have the blast radius of the whole queue.

    Refused where `wp_cron` is `false`. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (RunSiteWordPressCronEventBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteWordPressCronEventList]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: RunSiteWordPressCronEventBody,
) -> Error | SiteWordPressCronEventList | None:
    """Run one scheduled task now.

     Runs a single named task immediately and returns the queue as it then reads.

    ⛔ The hook is **confirmed to exist before it is run**. Running an unknown hook fails with the
    scheduler's own words, which we would surface as "we could not run it" — true, unactionable, and
    indistinguishable from a real failure. Naming it back is the difference, so a hook that has since
    disappeared is a refusal that says so.

    ⛔ This addresses **one named hook**, never "everything currently due". A button labelled with one
    task's name must not have the blast radius of the whole queue.

    Refused where `wp_cron` is `false`. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (RunSiteWordPressCronEventBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteWordPressCronEventList
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
