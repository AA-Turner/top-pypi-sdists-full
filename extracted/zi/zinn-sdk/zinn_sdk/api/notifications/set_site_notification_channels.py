from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_notification_channels import SiteNotificationChannels
from ...models.site_notification_channels_update import SiteNotificationChannelsUpdate
from ...types import UNSET, Response, Unset


def _get_kwargs(
    site_id: UUID,
    *,
    body: SiteNotificationChannelsUpdate,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/sites/{site_id}/notification-channels".format(
            site_id=quote(str(site_id), safe=""),
        ),
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteNotificationChannels | None:
    if response.status_code == 200:
        response_200 = SiteNotificationChannels.from_dict(response.json())

        return response_200

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteNotificationChannels]:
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
    body: SiteNotificationChannelsUpdate,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | SiteNotificationChannels]:
    """Replace this site's notification channels.

     The COMPLETE desired routing, sent as one document. A channel absent from the list is one the
    customer removed - a POST-only surface could not express removal, and the screen is a matrix the
    customer edits in several places before pressing save once.

    Refused `422` when `email_muted` is true and no listed destination is a non-e-mail channel that is
    verified and delivering. The check runs against the routing you are ABOUT to save, not the current
    one, so "connect Slack and turn e-mail off" works in a single request. It is refused at the point of
    asking rather than accepted and ignored: a toggle that accepts a value it will not honour reads as a
    broken setting.

    Args:
        site_id (UUID):
        org_id (UUID | Unset):
        body (SiteNotificationChannelsUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteNotificationChannels]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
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
    body: SiteNotificationChannelsUpdate,
    org_id: UUID | Unset = UNSET,
) -> Error | SiteNotificationChannels | None:
    """Replace this site's notification channels.

     The COMPLETE desired routing, sent as one document. A channel absent from the list is one the
    customer removed - a POST-only surface could not express removal, and the screen is a matrix the
    customer edits in several places before pressing save once.

    Refused `422` when `email_muted` is true and no listed destination is a non-e-mail channel that is
    verified and delivering. The check runs against the routing you are ABOUT to save, not the current
    one, so "connect Slack and turn e-mail off" works in a single request. It is refused at the point of
    asking rather than accepted and ignored: a toggle that accepts a value it will not honour reads as a
    broken setting.

    Args:
        site_id (UUID):
        org_id (UUID | Unset):
        body (SiteNotificationChannelsUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteNotificationChannels
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteNotificationChannelsUpdate,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | SiteNotificationChannels]:
    """Replace this site's notification channels.

     The COMPLETE desired routing, sent as one document. A channel absent from the list is one the
    customer removed - a POST-only surface could not express removal, and the screen is a matrix the
    customer edits in several places before pressing save once.

    Refused `422` when `email_muted` is true and no listed destination is a non-e-mail channel that is
    verified and delivering. The check runs against the routing you are ABOUT to save, not the current
    one, so "connect Slack and turn e-mail off" works in a single request. It is refused at the point of
    asking rather than accepted and ignored: a toggle that accepts a value it will not honour reads as a
    broken setting.

    Args:
        site_id (UUID):
        org_id (UUID | Unset):
        body (SiteNotificationChannelsUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteNotificationChannels]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteNotificationChannelsUpdate,
    org_id: UUID | Unset = UNSET,
) -> Error | SiteNotificationChannels | None:
    """Replace this site's notification channels.

     The COMPLETE desired routing, sent as one document. A channel absent from the list is one the
    customer removed - a POST-only surface could not express removal, and the screen is a matrix the
    customer edits in several places before pressing save once.

    Refused `422` when `email_muted` is true and no listed destination is a non-e-mail channel that is
    verified and delivering. The check runs against the routing you are ABOUT to save, not the current
    one, so "connect Slack and turn e-mail off" works in a single request. It is refused at the point of
    asking rather than accepted and ignored: a toggle that accepts a value it will not honour reads as a
    broken setting.

    Args:
        site_id (UUID):
        org_id (UUID | Unset):
        body (SiteNotificationChannelsUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteNotificationChannels
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
