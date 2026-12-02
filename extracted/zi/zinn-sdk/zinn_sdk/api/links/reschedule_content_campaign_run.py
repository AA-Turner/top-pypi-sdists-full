from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.content_campaign import ContentCampaign
from ...models.error import Error
from ...models.reschedule_content_campaign_run_body import RescheduleContentCampaignRunBody
from ...types import Response


def _get_kwargs(
    campaign_id: UUID,
    run_id: UUID,
    *,
    body: RescheduleContentCampaignRunBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/content/campaigns/{campaign_id}/runs/{run_id}".format(
            campaign_id=quote(str(campaign_id), safe=""),
            run_id=quote(str(run_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ContentCampaign | Error | None:
    if response.status_code == 200:
        response_200 = ContentCampaign.from_dict(response.json())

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
) -> Response[ContentCampaign | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    campaign_id: UUID,
    run_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: RescheduleContentCampaignRunBody,
) -> Response[ContentCampaign | Error]:
    """Move one queued article to a different moment.

     Refused with 422 once the article has started: its copy already exists and its placements already
    carry their own times, so "reschedule" would quietly mean something else. Gated on `links.edit`.

    Args:
        campaign_id (UUID):
        run_id (UUID):
        body (RescheduleContentCampaignRunBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContentCampaign | Error]
    """

    kwargs = _get_kwargs(
        campaign_id=campaign_id,
        run_id=run_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    campaign_id: UUID,
    run_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: RescheduleContentCampaignRunBody,
) -> ContentCampaign | Error | None:
    """Move one queued article to a different moment.

     Refused with 422 once the article has started: its copy already exists and its placements already
    carry their own times, so "reschedule" would quietly mean something else. Gated on `links.edit`.

    Args:
        campaign_id (UUID):
        run_id (UUID):
        body (RescheduleContentCampaignRunBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContentCampaign | Error
    """

    return sync_detailed(
        campaign_id=campaign_id,
        run_id=run_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    campaign_id: UUID,
    run_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: RescheduleContentCampaignRunBody,
) -> Response[ContentCampaign | Error]:
    """Move one queued article to a different moment.

     Refused with 422 once the article has started: its copy already exists and its placements already
    carry their own times, so "reschedule" would quietly mean something else. Gated on `links.edit`.

    Args:
        campaign_id (UUID):
        run_id (UUID):
        body (RescheduleContentCampaignRunBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContentCampaign | Error]
    """

    kwargs = _get_kwargs(
        campaign_id=campaign_id,
        run_id=run_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    campaign_id: UUID,
    run_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: RescheduleContentCampaignRunBody,
) -> ContentCampaign | Error | None:
    """Move one queued article to a different moment.

     Refused with 422 once the article has started: its copy already exists and its placements already
    carry their own times, so "reschedule" would quietly mean something else. Gated on `links.edit`.

    Args:
        campaign_id (UUID):
        run_id (UUID):
        body (RescheduleContentCampaignRunBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContentCampaign | Error
    """

    return (
        await asyncio_detailed(
            campaign_id=campaign_id,
            run_id=run_id,
            client=client,
            body=body,
        )
    ).parsed
