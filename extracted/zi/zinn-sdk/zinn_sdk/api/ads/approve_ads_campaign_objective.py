from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.approve_ads_campaign_objective_response_200 import ApproveAdsCampaignObjectiveResponse200
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
    campaign_id: str,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/connections/{connection_id}/objectives/{campaign_id}/approve".format(
            connection_id=quote(str(connection_id), safe=""),
            campaign_id=quote(str(campaign_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ApproveAdsCampaignObjectiveResponse200 | Error | None:
    if response.status_code == 200:
        response_200 = ApproveAdsCampaignObjectiveResponse200.from_dict(response.json())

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
) -> Response[ApproveAdsCampaignObjectiveResponse200 | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    connection_id: UUID,
    campaign_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[ApproveAdsCampaignObjectiveResponse200 | Error]:
    """A person's approval puts the proposed objective in force (za-184).

     Gated on `ads.manage`; audit action `ads.objective_approve`. `422 badState` when nothing is
    proposed. The account's audit starts at once: the bid-strategy ladder then judges the campaign
    against the objective. Any switch it implies is the ladder's own proposal — one step at a time, on
    the networks' minimums plus our margin, never while the campaign learns (the 14-day freeze), and
    sent only through the change queue with its Undo.

    Args:
        connection_id (UUID):
        campaign_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ApproveAdsCampaignObjectiveResponse200 | Error]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        campaign_id=campaign_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    campaign_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> ApproveAdsCampaignObjectiveResponse200 | Error | None:
    """A person's approval puts the proposed objective in force (za-184).

     Gated on `ads.manage`; audit action `ads.objective_approve`. `422 badState` when nothing is
    proposed. The account's audit starts at once: the bid-strategy ladder then judges the campaign
    against the objective. Any switch it implies is the ladder's own proposal — one step at a time, on
    the networks' minimums plus our margin, never while the campaign learns (the 14-day freeze), and
    sent only through the change queue with its Undo.

    Args:
        connection_id (UUID):
        campaign_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ApproveAdsCampaignObjectiveResponse200 | Error
    """

    return sync_detailed(
        connection_id=connection_id,
        campaign_id=campaign_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    campaign_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[ApproveAdsCampaignObjectiveResponse200 | Error]:
    """A person's approval puts the proposed objective in force (za-184).

     Gated on `ads.manage`; audit action `ads.objective_approve`. `422 badState` when nothing is
    proposed. The account's audit starts at once: the bid-strategy ladder then judges the campaign
    against the objective. Any switch it implies is the ladder's own proposal — one step at a time, on
    the networks' minimums plus our margin, never while the campaign learns (the 14-day freeze), and
    sent only through the change queue with its Undo.

    Args:
        connection_id (UUID):
        campaign_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ApproveAdsCampaignObjectiveResponse200 | Error]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        campaign_id=campaign_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    campaign_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> ApproveAdsCampaignObjectiveResponse200 | Error | None:
    """A person's approval puts the proposed objective in force (za-184).

     Gated on `ads.manage`; audit action `ads.objective_approve`. `422 badState` when nothing is
    proposed. The account's audit starts at once: the bid-strategy ladder then judges the campaign
    against the objective. Any switch it implies is the ladder's own proposal — one step at a time, on
    the networks' minimums plus our margin, never while the campaign learns (the 14-day freeze), and
    sent only through the change queue with its Undo.

    Args:
        connection_id (UUID):
        campaign_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ApproveAdsCampaignObjectiveResponse200 | Error
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            campaign_id=campaign_id,
            client=client,
        )
    ).parsed
