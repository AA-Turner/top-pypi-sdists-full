from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_notification_preferences_response_200 import ListNotificationPreferencesResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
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
        "url": "/v1/notification-preferences",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListNotificationPreferencesResponse200 | None:
    if response.status_code == 200:
        response_200 = ListNotificationPreferencesResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ListNotificationPreferencesResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | ListNotificationPreferencesResponse200]:
    """What you want to hear about, by topic.

     Every topic you receive mail on, with your current answer and whether it can be changed at all.

    A topic you may NOT silence is still returned, with `can_opt_out: false` and a `reason` naming the
    duty. Dropping it would be a screen that lies by omission: you would conclude we do not email about
    security, switch off everything visible, and be surprised by a suspension notice.

    A topic nobody receives anything on is omitted entirely - offering a switch for mail that does not
    exist invites you to turn it off and conclude the screen is broken.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListNotificationPreferencesResponse200]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Error | ListNotificationPreferencesResponse200 | None:
    """What you want to hear about, by topic.

     Every topic you receive mail on, with your current answer and whether it can be changed at all.

    A topic you may NOT silence is still returned, with `can_opt_out: false` and a `reason` naming the
    duty. Dropping it would be a screen that lies by omission: you would conclude we do not email about
    security, switch off everything visible, and be surprised by a suspension notice.

    A topic nobody receives anything on is omitted entirely - offering a switch for mail that does not
    exist invites you to turn it off and conclude the screen is broken.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListNotificationPreferencesResponse200
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | ListNotificationPreferencesResponse200]:
    """What you want to hear about, by topic.

     Every topic you receive mail on, with your current answer and whether it can be changed at all.

    A topic you may NOT silence is still returned, with `can_opt_out: false` and a `reason` naming the
    duty. Dropping it would be a screen that lies by omission: you would conclude we do not email about
    security, switch off everything visible, and be surprised by a suspension notice.

    A topic nobody receives anything on is omitted entirely - offering a switch for mail that does not
    exist invites you to turn it off and conclude the screen is broken.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListNotificationPreferencesResponse200]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Error | ListNotificationPreferencesResponse200 | None:
    """What you want to hear about, by topic.

     Every topic you receive mail on, with your current answer and whether it can be changed at all.

    A topic you may NOT silence is still returned, with `can_opt_out: false` and a `reason` naming the
    duty. Dropping it would be a screen that lies by omission: you would conclude we do not email about
    security, switch off everything visible, and be surprised by a suspension notice.

    A topic nobody receives anything on is omitted entirely - offering a switch for mail that does not
    exist invites you to turn it off and conclude the screen is broken.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListNotificationPreferencesResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
        )
    ).parsed
