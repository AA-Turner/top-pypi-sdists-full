from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.resume_zinn_campaigns_pause_response_200 import ResumeZinnCampaignsPauseResponse200
from ...types import Response


def _get_kwargs(
    pause_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/zinn-campaigns/pauses/{pause_id}/resume".format(
            pause_id=quote(str(pause_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ResumeZinnCampaignsPauseResponse200 | None:
    if response.status_code == 200:
        response_200 = ResumeZinnCampaignsPauseResponse200.from_dict(response.json())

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
) -> Response[Error | ResumeZinnCampaignsPauseResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    pause_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ResumeZinnCampaignsPauseResponse200]:
    """Resume one customer's paused SMS/WhatsApp channel (staff).

     Closes this pause AND every other open pause of the same organisation's channel (a second spike row
    opened while staff were looking must not keep the customer paused). Audited
    (`email_marketing.channel.resume`). Requires `abuse.manage`.

    Args:
        pause_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ResumeZinnCampaignsPauseResponse200]
    """

    kwargs = _get_kwargs(
        pause_id=pause_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    pause_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | ResumeZinnCampaignsPauseResponse200 | None:
    """Resume one customer's paused SMS/WhatsApp channel (staff).

     Closes this pause AND every other open pause of the same organisation's channel (a second spike row
    opened while staff were looking must not keep the customer paused). Audited
    (`email_marketing.channel.resume`). Requires `abuse.manage`.

    Args:
        pause_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ResumeZinnCampaignsPauseResponse200
    """

    return sync_detailed(
        pause_id=pause_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    pause_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ResumeZinnCampaignsPauseResponse200]:
    """Resume one customer's paused SMS/WhatsApp channel (staff).

     Closes this pause AND every other open pause of the same organisation's channel (a second spike row
    opened while staff were looking must not keep the customer paused). Audited
    (`email_marketing.channel.resume`). Requires `abuse.manage`.

    Args:
        pause_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ResumeZinnCampaignsPauseResponse200]
    """

    kwargs = _get_kwargs(
        pause_id=pause_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    pause_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | ResumeZinnCampaignsPauseResponse200 | None:
    """Resume one customer's paused SMS/WhatsApp channel (staff).

     Closes this pause AND every other open pause of the same organisation's channel (a second spike row
    opened while staff were looking must not keep the customer paused). Audited
    (`email_marketing.channel.resume`). Requires `abuse.manage`.

    Args:
        pause_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ResumeZinnCampaignsPauseResponse200
    """

    return (
        await asyncio_detailed(
            pause_id=pause_id,
            client=client,
        )
    ).parsed
