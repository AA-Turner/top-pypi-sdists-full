from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.site_notification_channels import SiteNotificationChannels
from ...types import UNSET, Response, Unset


def _get_kwargs(
    site_id: UUID,
    *,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/notification-channels".format(
            site_id=quote(str(site_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> SiteNotificationChannels | None:
    if response.status_code == 200:
        response_200 = SiteNotificationChannels.from_dict(response.json())

        return response_200

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[SiteNotificationChannels]:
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
    org_id: UUID | Unset = UNSET,
) -> Response[SiteNotificationChannels]:
    """Which channels this site's notifications go to.

     The destinations this site routes to, plus whether e-mail is currently being sent.

    The response carries BOTH what the customer asked for (`email_muted`) and what is actually happening
    (`email_active`, `email_reason`), and they can differ. E-mail may be switched off only while another
    channel is connected and healthy; if every alternative goes bad, e-mail resumes on its own and
    `overriding_choice` is true. A client that rendered only the stored flag would show a toggle that
    disagrees with the customer's inbox - which is the exact failure this feature exists to prevent,
    because the notification telling you Slack has died would otherwise go to Slack.

    Args:
        site_id (UUID):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[SiteNotificationChannels]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> SiteNotificationChannels | None:
    """Which channels this site's notifications go to.

     The destinations this site routes to, plus whether e-mail is currently being sent.

    The response carries BOTH what the customer asked for (`email_muted`) and what is actually happening
    (`email_active`, `email_reason`), and they can differ. E-mail may be switched off only while another
    channel is connected and healthy; if every alternative goes bad, e-mail resumes on its own and
    `overriding_choice` is true. A client that rendered only the stored flag would show a toggle that
    disagrees with the customer's inbox - which is the exact failure this feature exists to prevent,
    because the notification telling you Slack has died would otherwise go to Slack.

    Args:
        site_id (UUID):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        SiteNotificationChannels
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[SiteNotificationChannels]:
    """Which channels this site's notifications go to.

     The destinations this site routes to, plus whether e-mail is currently being sent.

    The response carries BOTH what the customer asked for (`email_muted`) and what is actually happening
    (`email_active`, `email_reason`), and they can differ. E-mail may be switched off only while another
    channel is connected and healthy; if every alternative goes bad, e-mail resumes on its own and
    `overriding_choice` is true. A client that rendered only the stored flag would show a toggle that
    disagrees with the customer's inbox - which is the exact failure this feature exists to prevent,
    because the notification telling you Slack has died would otherwise go to Slack.

    Args:
        site_id (UUID):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[SiteNotificationChannels]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> SiteNotificationChannels | None:
    """Which channels this site's notifications go to.

     The destinations this site routes to, plus whether e-mail is currently being sent.

    The response carries BOTH what the customer asked for (`email_muted`) and what is actually happening
    (`email_active`, `email_reason`), and they can differ. E-mail may be switched off only while another
    channel is connected and healthy; if every alternative goes bad, e-mail resumes on its own and
    `overriding_choice` is true. A client that rendered only the stored flag would show a toggle that
    disagrees with the customer's inbox - which is the exact failure this feature exists to prevent,
    because the notification telling you Slack has died would otherwise go to Slack.

    Args:
        site_id (UUID):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        SiteNotificationChannels
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            org_id=org_id,
        )
    ).parsed
