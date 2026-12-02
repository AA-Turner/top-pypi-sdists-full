from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_organic_update import AdsOrganicUpdate
from ...models.error import Error
from ...models.update_ads_organic_response_200 import UpdateAdsOrganicResponse200
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
    *,
    body: AdsOrganicUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/ads/connections/{connection_id}/organic".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | UpdateAdsOrganicResponse200 | None:
    if response.status_code == 200:
        response_200 = UpdateAdsOrganicResponse200.from_dict(response.json())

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
) -> Response[Error | UpdateAdsOrganicResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdsOrganicUpdate,
) -> Response[Error | UpdateAdsOrganicResponse200]:
    """Pick the Search Console property and edit the paid-vs-organic saver (za-191, za-N3).

     Gated on `ads.manage`; audit action `ads.organic_settings`. Every threshold is the customer's; each
    must sit inside its `bounds`. Where the site ranks at the top organically (`organic_top_position`,
    with `organic_min_clicks`) and paid adds nothing measured (`organic_paid_min_clicks` clicks, no
    conversion), the daily audit PROPOSES lowering the bid by `organic_lower_pct` or pausing the keyword
    (`organic_saver_action`); where organic is weaker than `organic_weak_position` and the keyword
    converts, it proposes raising the bid by `organic_raise_pct`. Every proposal waits for approval in
    the changes queue; a keyword proposed is left alone for `organic_cooldown_days`. `site` must be one
    of the properties `listAdsOrganicSites` returns (empty string stops the reading). `422
    organicInvalid` (the field is named) · `organicSiteUnknown` · `organicNeedsScope` ·
    `organicUnavailable` · `organicGoogleOnly`.

    Args:
        connection_id (UUID):
        body (AdsOrganicUpdate): Any of the thresholds, and/or the Search Console property
            (`site`).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | UpdateAdsOrganicResponse200]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdsOrganicUpdate,
) -> Error | UpdateAdsOrganicResponse200 | None:
    """Pick the Search Console property and edit the paid-vs-organic saver (za-191, za-N3).

     Gated on `ads.manage`; audit action `ads.organic_settings`. Every threshold is the customer's; each
    must sit inside its `bounds`. Where the site ranks at the top organically (`organic_top_position`,
    with `organic_min_clicks`) and paid adds nothing measured (`organic_paid_min_clicks` clicks, no
    conversion), the daily audit PROPOSES lowering the bid by `organic_lower_pct` or pausing the keyword
    (`organic_saver_action`); where organic is weaker than `organic_weak_position` and the keyword
    converts, it proposes raising the bid by `organic_raise_pct`. Every proposal waits for approval in
    the changes queue; a keyword proposed is left alone for `organic_cooldown_days`. `site` must be one
    of the properties `listAdsOrganicSites` returns (empty string stops the reading). `422
    organicInvalid` (the field is named) · `organicSiteUnknown` · `organicNeedsScope` ·
    `organicUnavailable` · `organicGoogleOnly`.

    Args:
        connection_id (UUID):
        body (AdsOrganicUpdate): Any of the thresholds, and/or the Search Console property
            (`site`).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | UpdateAdsOrganicResponse200
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdsOrganicUpdate,
) -> Response[Error | UpdateAdsOrganicResponse200]:
    """Pick the Search Console property and edit the paid-vs-organic saver (za-191, za-N3).

     Gated on `ads.manage`; audit action `ads.organic_settings`. Every threshold is the customer's; each
    must sit inside its `bounds`. Where the site ranks at the top organically (`organic_top_position`,
    with `organic_min_clicks`) and paid adds nothing measured (`organic_paid_min_clicks` clicks, no
    conversion), the daily audit PROPOSES lowering the bid by `organic_lower_pct` or pausing the keyword
    (`organic_saver_action`); where organic is weaker than `organic_weak_position` and the keyword
    converts, it proposes raising the bid by `organic_raise_pct`. Every proposal waits for approval in
    the changes queue; a keyword proposed is left alone for `organic_cooldown_days`. `site` must be one
    of the properties `listAdsOrganicSites` returns (empty string stops the reading). `422
    organicInvalid` (the field is named) · `organicSiteUnknown` · `organicNeedsScope` ·
    `organicUnavailable` · `organicGoogleOnly`.

    Args:
        connection_id (UUID):
        body (AdsOrganicUpdate): Any of the thresholds, and/or the Search Console property
            (`site`).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | UpdateAdsOrganicResponse200]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdsOrganicUpdate,
) -> Error | UpdateAdsOrganicResponse200 | None:
    """Pick the Search Console property and edit the paid-vs-organic saver (za-191, za-N3).

     Gated on `ads.manage`; audit action `ads.organic_settings`. Every threshold is the customer's; each
    must sit inside its `bounds`. Where the site ranks at the top organically (`organic_top_position`,
    with `organic_min_clicks`) and paid adds nothing measured (`organic_paid_min_clicks` clicks, no
    conversion), the daily audit PROPOSES lowering the bid by `organic_lower_pct` or pausing the keyword
    (`organic_saver_action`); where organic is weaker than `organic_weak_position` and the keyword
    converts, it proposes raising the bid by `organic_raise_pct`. Every proposal waits for approval in
    the changes queue; a keyword proposed is left alone for `organic_cooldown_days`. `site` must be one
    of the properties `listAdsOrganicSites` returns (empty string stops the reading). `422
    organicInvalid` (the field is named) · `organicSiteUnknown` · `organicNeedsScope` ·
    `organicUnavailable` · `organicGoogleOnly`.

    Args:
        connection_id (UUID):
        body (AdsOrganicUpdate): Any of the thresholds, and/or the Search Console property
            (`site`).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | UpdateAdsOrganicResponse200
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
            body=body,
        )
    ).parsed
