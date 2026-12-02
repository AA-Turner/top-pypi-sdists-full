from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_launch_brief import AdsLaunchBrief
from ...models.create_ads_launch_brief_body import CreateAdsLaunchBriefBody
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: CreateAdsLaunchBriefBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/briefs",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AdsLaunchBrief | Error | None:
    if response.status_code == 201:
        response_201 = AdsLaunchBrief.from_dict(response.json())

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


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AdsLaunchBrief | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: CreateAdsLaunchBriefBody,
) -> Response[AdsLaunchBrief | Error]:
    """Save one brief for many networks and start reading the site.

     Gated on `ads.manage`; audit action `ads.brief_create` (za-291). The brief belongs to an offering
    (`offering_id`, else a website offering is made from `url`) and owns ONE Simple-mode build: the site
    is read once (`getAdsBuild` follows it; review and build the plan there), then each network's plan
    is made from it with `planAdsLaunchBrief`.

    Args:
        body (CreateAdsLaunchBriefBody): Either `build_id` (adopt a Simple-mode build), or
            `monthly_budget_minor` and `currency` with `url` or `offering_id`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsLaunchBrief | Error]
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
    body: CreateAdsLaunchBriefBody,
) -> AdsLaunchBrief | Error | None:
    """Save one brief for many networks and start reading the site.

     Gated on `ads.manage`; audit action `ads.brief_create` (za-291). The brief belongs to an offering
    (`offering_id`, else a website offering is made from `url`) and owns ONE Simple-mode build: the site
    is read once (`getAdsBuild` follows it; review and build the plan there), then each network's plan
    is made from it with `planAdsLaunchBrief`.

    Args:
        body (CreateAdsLaunchBriefBody): Either `build_id` (adopt a Simple-mode build), or
            `monthly_budget_minor` and `currency` with `url` or `offering_id`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsLaunchBrief | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: CreateAdsLaunchBriefBody,
) -> Response[AdsLaunchBrief | Error]:
    """Save one brief for many networks and start reading the site.

     Gated on `ads.manage`; audit action `ads.brief_create` (za-291). The brief belongs to an offering
    (`offering_id`, else a website offering is made from `url`) and owns ONE Simple-mode build: the site
    is read once (`getAdsBuild` follows it; review and build the plan there), then each network's plan
    is made from it with `planAdsLaunchBrief`.

    Args:
        body (CreateAdsLaunchBriefBody): Either `build_id` (adopt a Simple-mode build), or
            `monthly_budget_minor` and `currency` with `url` or `offering_id`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsLaunchBrief | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: CreateAdsLaunchBriefBody,
) -> AdsLaunchBrief | Error | None:
    """Save one brief for many networks and start reading the site.

     Gated on `ads.manage`; audit action `ads.brief_create` (za-291). The brief belongs to an offering
    (`offering_id`, else a website offering is made from `url`) and owns ONE Simple-mode build: the site
    is read once (`getAdsBuild` follows it; review and build the plan there), then each network's plan
    is made from it with `planAdsLaunchBrief`.

    Args:
        body (CreateAdsLaunchBriefBody): Either `build_id` (adopt a Simple-mode build), or
            `monthly_budget_minor` and `currency` with `url` or `offering_id`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsLaunchBrief | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
