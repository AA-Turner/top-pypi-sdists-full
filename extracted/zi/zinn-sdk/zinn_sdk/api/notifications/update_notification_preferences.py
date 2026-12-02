from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.update_notification_preferences_body import UpdateNotificationPreferencesBody
from ...models.update_notification_preferences_response_200 import UpdateNotificationPreferencesResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: UpdateNotificationPreferencesBody,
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
        "url": "/v1/notification-preferences",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | UpdateNotificationPreferencesResponse200 | None:
    if response.status_code == 200:
        response_200 = UpdateNotificationPreferencesResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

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
) -> Response[Error | UpdateNotificationPreferencesResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: UpdateNotificationPreferencesBody,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | UpdateNotificationPreferencesResponse200]:
    """Turn a topic's mail on or off.

     Sets your own answer, or the organization's default when `for_organization` is true.

    Your own answer outranks your organization's, in BOTH directions - so an admin silencing a topic for
    everyone does not lock out the one colleague who needs it.

    `user_id` is never read from the body. The row is written for the authenticated principal, because a
    member of an organization must not be able to silence a colleague's mail.

    Turning off a topic whose every message is one we are obliged to send answers **422** naming the
    topic and the duty - never a silent drop, which would leave you believing you had unsubscribed.

    Args:
        org_id (UUID | Unset):
        body (UpdateNotificationPreferencesBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | UpdateNotificationPreferencesResponse200]
    """

    kwargs = _get_kwargs(
        body=body,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: UpdateNotificationPreferencesBody,
    org_id: UUID | Unset = UNSET,
) -> Error | UpdateNotificationPreferencesResponse200 | None:
    """Turn a topic's mail on or off.

     Sets your own answer, or the organization's default when `for_organization` is true.

    Your own answer outranks your organization's, in BOTH directions - so an admin silencing a topic for
    everyone does not lock out the one colleague who needs it.

    `user_id` is never read from the body. The row is written for the authenticated principal, because a
    member of an organization must not be able to silence a colleague's mail.

    Turning off a topic whose every message is one we are obliged to send answers **422** naming the
    topic and the duty - never a silent drop, which would leave you believing you had unsubscribed.

    Args:
        org_id (UUID | Unset):
        body (UpdateNotificationPreferencesBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | UpdateNotificationPreferencesResponse200
    """

    return sync_detailed(
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: UpdateNotificationPreferencesBody,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | UpdateNotificationPreferencesResponse200]:
    """Turn a topic's mail on or off.

     Sets your own answer, or the organization's default when `for_organization` is true.

    Your own answer outranks your organization's, in BOTH directions - so an admin silencing a topic for
    everyone does not lock out the one colleague who needs it.

    `user_id` is never read from the body. The row is written for the authenticated principal, because a
    member of an organization must not be able to silence a colleague's mail.

    Turning off a topic whose every message is one we are obliged to send answers **422** naming the
    topic and the duty - never a silent drop, which would leave you believing you had unsubscribed.

    Args:
        org_id (UUID | Unset):
        body (UpdateNotificationPreferencesBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | UpdateNotificationPreferencesResponse200]
    """

    kwargs = _get_kwargs(
        body=body,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: UpdateNotificationPreferencesBody,
    org_id: UUID | Unset = UNSET,
) -> Error | UpdateNotificationPreferencesResponse200 | None:
    """Turn a topic's mail on or off.

     Sets your own answer, or the organization's default when `for_organization` is true.

    Your own answer outranks your organization's, in BOTH directions - so an admin silencing a topic for
    everyone does not lock out the one colleague who needs it.

    `user_id` is never read from the body. The row is written for the authenticated principal, because a
    member of an organization must not be able to silence a colleague's mail.

    Turning off a topic whose every message is one we are obliged to send answers **422** naming the
    topic and the duty - never a silent drop, which would leave you believing you had unsubscribed.

    Args:
        org_id (UUID | Unset):
        body (UpdateNotificationPreferencesBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | UpdateNotificationPreferencesResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
