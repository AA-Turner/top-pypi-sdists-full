from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.push_device import PushDevice
from ...models.register_push_device_body import RegisterPushDeviceBody
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: RegisterPushDeviceBody,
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
        "method": "post",
        "url": "/v1/me/push-devices",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | PushDevice | None:
    if response.status_code == 200:
        response_200 = PushDevice.from_dict(response.json())

        return response_200

    if response.status_code == 201:
        response_201 = PushDevice.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | PushDevice]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: RegisterPushDeviceBody,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | PushDevice]:
    """Register (or re-register) this phone for alerts.

     Called by the app after the customer allows notifications, and again whenever the push token
    rotates. The token is PROVED first with a silent dry run at the push service, so the phone is
    created already verified and a token the service refuses is refused here (422) instead of being
    stored to fail on a real alert. One row per install: the same `installation_id` updates its row
    (200); a new install creates one (201). A token another person in this organisation held on the same
    phone moves to the caller.

    Args:
        org_id (UUID | Unset):
        body (RegisterPushDeviceBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PushDevice]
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
    body: RegisterPushDeviceBody,
    org_id: UUID | Unset = UNSET,
) -> Error | PushDevice | None:
    """Register (or re-register) this phone for alerts.

     Called by the app after the customer allows notifications, and again whenever the push token
    rotates. The token is PROVED first with a silent dry run at the push service, so the phone is
    created already verified and a token the service refuses is refused here (422) instead of being
    stored to fail on a real alert. One row per install: the same `installation_id` updates its row
    (200); a new install creates one (201). A token another person in this organisation held on the same
    phone moves to the caller.

    Args:
        org_id (UUID | Unset):
        body (RegisterPushDeviceBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PushDevice
    """

    return sync_detailed(
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: RegisterPushDeviceBody,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | PushDevice]:
    """Register (or re-register) this phone for alerts.

     Called by the app after the customer allows notifications, and again whenever the push token
    rotates. The token is PROVED first with a silent dry run at the push service, so the phone is
    created already verified and a token the service refuses is refused here (422) instead of being
    stored to fail on a real alert. One row per install: the same `installation_id` updates its row
    (200); a new install creates one (201). A token another person in this organisation held on the same
    phone moves to the caller.

    Args:
        org_id (UUID | Unset):
        body (RegisterPushDeviceBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PushDevice]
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
    body: RegisterPushDeviceBody,
    org_id: UUID | Unset = UNSET,
) -> Error | PushDevice | None:
    """Register (or re-register) this phone for alerts.

     Called by the app after the customer allows notifications, and again whenever the push token
    rotates. The token is PROVED first with a silent dry run at the push service, so the phone is
    created already verified and a token the service refuses is refused here (422) instead of being
    stored to fail on a real alert. One row per install: the same `installation_id` updates its row
    (200); a new install creates one (201). A token another person in this organisation held on the same
    phone moves to the caller.

    Args:
        org_id (UUID | Unset):
        body (RegisterPushDeviceBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PushDevice
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
