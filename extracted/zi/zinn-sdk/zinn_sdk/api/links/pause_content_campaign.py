from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.content_campaign_action_result import ContentCampaignActionResult
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    campaign_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/content/campaigns/{campaign_id}/pause".format(
            campaign_id=quote(str(campaign_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ContentCampaignActionResult | Error | None:
    if response.status_code == 200:
        response_200 = ContentCampaignActionResult.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ContentCampaignActionResult | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    campaign_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[ContentCampaignActionResult | Error]:
    """Hold every article that has not started.

     Holds every queued article. Acts only on articles that have **not started** — one already being
    written has been paid for, and one already published is on a customer's site, so pausing cannot mean
    un-publishing and must not appear to. `affected` is how many were actually held, so a screen can say
    *"paused 8 of 12"* rather than reporting a silent success the customer's own queue contradicts.
    Gated on `links.edit`.

    Args:
        campaign_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContentCampaignActionResult | Error]
    """

    kwargs = _get_kwargs(
        campaign_id=campaign_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    campaign_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> ContentCampaignActionResult | Error | None:
    """Hold every article that has not started.

     Holds every queued article. Acts only on articles that have **not started** — one already being
    written has been paid for, and one already published is on a customer's site, so pausing cannot mean
    un-publishing and must not appear to. `affected` is how many were actually held, so a screen can say
    *"paused 8 of 12"* rather than reporting a silent success the customer's own queue contradicts.
    Gated on `links.edit`.

    Args:
        campaign_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContentCampaignActionResult | Error
    """

    return sync_detailed(
        campaign_id=campaign_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    campaign_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[ContentCampaignActionResult | Error]:
    """Hold every article that has not started.

     Holds every queued article. Acts only on articles that have **not started** — one already being
    written has been paid for, and one already published is on a customer's site, so pausing cannot mean
    un-publishing and must not appear to. `affected` is how many were actually held, so a screen can say
    *"paused 8 of 12"* rather than reporting a silent success the customer's own queue contradicts.
    Gated on `links.edit`.

    Args:
        campaign_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContentCampaignActionResult | Error]
    """

    kwargs = _get_kwargs(
        campaign_id=campaign_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    campaign_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> ContentCampaignActionResult | Error | None:
    """Hold every article that has not started.

     Holds every queued article. Acts only on articles that have **not started** — one already being
    written has been paid for, and one already published is on a customer's site, so pausing cannot mean
    un-publishing and must not appear to. `affected` is how many were actually held, so a screen can say
    *"paused 8 of 12"* rather than reporting a silent success the customer's own queue contradicts.
    Gated on `links.edit`.

    Args:
        campaign_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContentCampaignActionResult | Error
    """

    return (
        await asyncio_detailed(
            campaign_id=campaign_id,
            client=client,
        )
    ).parsed
