from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_storage import SiteStorage
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/storage".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SiteStorage | None:
    if response.status_code == 200:
        response_200 = SiteStorage.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | SiteStorage]:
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
) -> Response[Error | SiteStorage]:
    """Read a site's storage, its extra storage packs and what it can buy.

     Extra storage for one website (s1014 STORAGE, docs/157 §S): the site's disk and file usage against
    its ceiling (`base` from its plan, `packs` added by extra storage), the packs it holds (each
    removable only while the site fits without it), and the three packs on sale — 10 GB, 50 GB and 100
    GB a month, each adding 10,000 files per GB — priced in the caller's currency, with today's prorated
    first charge (`first_charge_minor`, to the plan's renewal day `renews_on`). `can_buy` is the
    purchase door's own answer; when the site's server cannot back the pack and another server in its
    pool can, `refusal_code` is `box_full` and `move_available` is true (see `moveSiteForStorage`).
    `plan_suggestion` names a plan upgrade that gives the same space for the pack's price or less, when
    one exists. `lapse` is set while a pack that ended is still in use (the site keeps its space for a
    grace period, then only new growth stops). Buy a pack through `purchaseExtra` (`POST
    /v1/extras/extra_storage_10gb/purchase` with `site_id`). Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteStorage]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteStorage | None:
    """Read a site's storage, its extra storage packs and what it can buy.

     Extra storage for one website (s1014 STORAGE, docs/157 §S): the site's disk and file usage against
    its ceiling (`base` from its plan, `packs` added by extra storage), the packs it holds (each
    removable only while the site fits without it), and the three packs on sale — 10 GB, 50 GB and 100
    GB a month, each adding 10,000 files per GB — priced in the caller's currency, with today's prorated
    first charge (`first_charge_minor`, to the plan's renewal day `renews_on`). `can_buy` is the
    purchase door's own answer; when the site's server cannot back the pack and another server in its
    pool can, `refusal_code` is `box_full` and `move_available` is true (see `moveSiteForStorage`).
    `plan_suggestion` names a plan upgrade that gives the same space for the pack's price or less, when
    one exists. `lapse` is set while a pack that ended is still in use (the site keeps its space for a
    grace period, then only new growth stops). Buy a pack through `purchaseExtra` (`POST
    /v1/extras/extra_storage_10gb/purchase` with `site_id`). Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteStorage
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteStorage]:
    """Read a site's storage, its extra storage packs and what it can buy.

     Extra storage for one website (s1014 STORAGE, docs/157 §S): the site's disk and file usage against
    its ceiling (`base` from its plan, `packs` added by extra storage), the packs it holds (each
    removable only while the site fits without it), and the three packs on sale — 10 GB, 50 GB and 100
    GB a month, each adding 10,000 files per GB — priced in the caller's currency, with today's prorated
    first charge (`first_charge_minor`, to the plan's renewal day `renews_on`). `can_buy` is the
    purchase door's own answer; when the site's server cannot back the pack and another server in its
    pool can, `refusal_code` is `box_full` and `move_available` is true (see `moveSiteForStorage`).
    `plan_suggestion` names a plan upgrade that gives the same space for the pack's price or less, when
    one exists. `lapse` is set while a pack that ended is still in use (the site keeps its space for a
    grace period, then only new growth stops). Buy a pack through `purchaseExtra` (`POST
    /v1/extras/extra_storage_10gb/purchase` with `site_id`). Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteStorage]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteStorage | None:
    """Read a site's storage, its extra storage packs and what it can buy.

     Extra storage for one website (s1014 STORAGE, docs/157 §S): the site's disk and file usage against
    its ceiling (`base` from its plan, `packs` added by extra storage), the packs it holds (each
    removable only while the site fits without it), and the three packs on sale — 10 GB, 50 GB and 100
    GB a month, each adding 10,000 files per GB — priced in the caller's currency, with today's prorated
    first charge (`first_charge_minor`, to the plan's renewal day `renews_on`). `can_buy` is the
    purchase door's own answer; when the site's server cannot back the pack and another server in its
    pool can, `refusal_code` is `box_full` and `move_available` is true (see `moveSiteForStorage`).
    `plan_suggestion` names a plan upgrade that gives the same space for the pack's price or less, when
    one exists. `lapse` is set while a pack that ended is still in use (the site keeps its space for a
    grace period, then only new growth stops). Buy a pack through `purchaseExtra` (`POST
    /v1/extras/extra_storage_10gb/purchase` with `site_id`). Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteStorage
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
