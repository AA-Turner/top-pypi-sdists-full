from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_seo_autopilot_site_offer_preview import GetSeoAutopilotSiteOfferPreview
from ...models.seo_autopilot_site_offer import SeoAutopilotSiteOffer
from ...types import UNSET, Response, Unset


def _get_kwargs(
    site_id: UUID,
    *,
    preview: GetSeoAutopilotSiteOfferPreview | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_preview: str | Unset = UNSET
    if not isinstance(preview, Unset):
        json_preview = preview.value

    params["preview"] = json_preview

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/seo-autopilot/site-offers/{site_id}".format(
            site_id=quote(str(site_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SeoAutopilotSiteOffer | None:
    if response.status_code == 200:
        response_200 = SeoAutopilotSiteOffer.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SeoAutopilotSiteOffer]:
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
    preview: GetSeoAutopilotSiteOfferPreview | Unset = UNSET,
) -> Response[Error | SeoAutopilotSiteOffer]:
    """May this site be offered SEO Autopilot in the dashboard?

     SEOUPSELL (owner 2026-12-14). The one answer the site control panel's SEO tile, the site page's SEO
    Autopilot card and the after-create nudge draw from. `offer` is false, with `reason`, for a test or
    internal organisation (`test_org`), an organisation that is suspended or closed
    (`not_in_good_standing`), a site that is not a real customer site on its own domain
    (`not_a_real_site`), a site already on a plan (`on_plan`), or when no plan is on sale
    (`not_on_sale`). `plan` is the plan the surfaces open (the Starter tier, or its adult / gambling
    variant), bought at `/billing/add-ons/{code}?site={siteId}`; a plan bought for a site pays for that
    site's brand. `?preview=1` lets our own test organisations see what a customer sees (it skips only
    the test-org clause). Readable by any member; spends nothing.

    Args:
        site_id (UUID):
        preview (GetSeoAutopilotSiteOfferPreview | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoAutopilotSiteOffer]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        preview=preview,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    preview: GetSeoAutopilotSiteOfferPreview | Unset = UNSET,
) -> Error | SeoAutopilotSiteOffer | None:
    """May this site be offered SEO Autopilot in the dashboard?

     SEOUPSELL (owner 2026-12-14). The one answer the site control panel's SEO tile, the site page's SEO
    Autopilot card and the after-create nudge draw from. `offer` is false, with `reason`, for a test or
    internal organisation (`test_org`), an organisation that is suspended or closed
    (`not_in_good_standing`), a site that is not a real customer site on its own domain
    (`not_a_real_site`), a site already on a plan (`on_plan`), or when no plan is on sale
    (`not_on_sale`). `plan` is the plan the surfaces open (the Starter tier, or its adult / gambling
    variant), bought at `/billing/add-ons/{code}?site={siteId}`; a plan bought for a site pays for that
    site's brand. `?preview=1` lets our own test organisations see what a customer sees (it skips only
    the test-org clause). Readable by any member; spends nothing.

    Args:
        site_id (UUID):
        preview (GetSeoAutopilotSiteOfferPreview | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoAutopilotSiteOffer
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
        preview=preview,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    preview: GetSeoAutopilotSiteOfferPreview | Unset = UNSET,
) -> Response[Error | SeoAutopilotSiteOffer]:
    """May this site be offered SEO Autopilot in the dashboard?

     SEOUPSELL (owner 2026-12-14). The one answer the site control panel's SEO tile, the site page's SEO
    Autopilot card and the after-create nudge draw from. `offer` is false, with `reason`, for a test or
    internal organisation (`test_org`), an organisation that is suspended or closed
    (`not_in_good_standing`), a site that is not a real customer site on its own domain
    (`not_a_real_site`), a site already on a plan (`on_plan`), or when no plan is on sale
    (`not_on_sale`). `plan` is the plan the surfaces open (the Starter tier, or its adult / gambling
    variant), bought at `/billing/add-ons/{code}?site={siteId}`; a plan bought for a site pays for that
    site's brand. `?preview=1` lets our own test organisations see what a customer sees (it skips only
    the test-org clause). Readable by any member; spends nothing.

    Args:
        site_id (UUID):
        preview (GetSeoAutopilotSiteOfferPreview | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoAutopilotSiteOffer]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        preview=preview,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    preview: GetSeoAutopilotSiteOfferPreview | Unset = UNSET,
) -> Error | SeoAutopilotSiteOffer | None:
    """May this site be offered SEO Autopilot in the dashboard?

     SEOUPSELL (owner 2026-12-14). The one answer the site control panel's SEO tile, the site page's SEO
    Autopilot card and the after-create nudge draw from. `offer` is false, with `reason`, for a test or
    internal organisation (`test_org`), an organisation that is suspended or closed
    (`not_in_good_standing`), a site that is not a real customer site on its own domain
    (`not_a_real_site`), a site already on a plan (`on_plan`), or when no plan is on sale
    (`not_on_sale`). `plan` is the plan the surfaces open (the Starter tier, or its adult / gambling
    variant), bought at `/billing/add-ons/{code}?site={siteId}`; a plan bought for a site pays for that
    site's brand. `?preview=1` lets our own test organisations see what a customer sees (it skips only
    the test-org clause). Readable by any member; spends nothing.

    Args:
        site_id (UUID):
        preview (GetSeoAutopilotSiteOfferPreview | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoAutopilotSiteOffer
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            preview=preview,
        )
    ).parsed
