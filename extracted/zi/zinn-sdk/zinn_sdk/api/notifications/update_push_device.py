from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.push_device import PushDevice
from ...models.update_push_device_body import UpdatePushDeviceBody
from ...types import UNSET, Response, Unset


def _get_kwargs(
    device_id: UUID,
    *,
    body: UpdatePushDeviceBody,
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
        "method": "patch",
        "url": "/v1/me/push-devices/{device_id}".format(
            device_id=quote(str(device_id), safe=""),
        ),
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

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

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
    device_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UpdatePushDeviceBody,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | PushDevice]:
    """Change this phone's name, language, time zone or quiet hours.

     Quiet hours are minutes after local midnight in the phone's `time_zone`. A window may cross midnight
    (22:00 to 07:00 is `quiet_start=1320`, `quiet_end=420`); equal start and end is an EMPTY window,
    never all day. During quiet hours an alert to this phone is skipped and recorded as skipped in the
    delivery log; every other destination still receives it.

    Args:
        device_id (UUID):
        org_id (UUID | Unset):
        body (UpdatePushDeviceBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PushDevice]
    """

    kwargs = _get_kwargs(
        device_id=device_id,
        body=body,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    device_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UpdatePushDeviceBody,
    org_id: UUID | Unset = UNSET,
) -> Error | PushDevice | None:
    """Change this phone's name, language, time zone or quiet hours.

     Quiet hours are minutes after local midnight in the phone's `time_zone`. A window may cross midnight
    (22:00 to 07:00 is `quiet_start=1320`, `quiet_end=420`); equal start and end is an EMPTY window,
    never all day. During quiet hours an alert to this phone is skipped and recorded as skipped in the
    delivery log; every other destination still receives it.

    Args:
        device_id (UUID):
        org_id (UUID | Unset):
        body (UpdatePushDeviceBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PushDevice
    """

    return sync_detailed(
        device_id=device_id,
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    device_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UpdatePushDeviceBody,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | PushDevice]:
    """Change this phone's name, language, time zone or quiet hours.

     Quiet hours are minutes after local midnight in the phone's `time_zone`. A window may cross midnight
    (22:00 to 07:00 is `quiet_start=1320`, `quiet_end=420`); equal start and end is an EMPTY window,
    never all day. During quiet hours an alert to this phone is skipped and recorded as skipped in the
    delivery log; every other destination still receives it.

    Args:
        device_id (UUID):
        org_id (UUID | Unset):
        body (UpdatePushDeviceBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PushDevice]
    """

    kwargs = _get_kwargs(
        device_id=device_id,
        body=body,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    device_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UpdatePushDeviceBody,
    org_id: UUID | Unset = UNSET,
) -> Error | PushDevice | None:
    """Change this phone's name, language, time zone or quiet hours.

     Quiet hours are minutes after local midnight in the phone's `time_zone`. A window may cross midnight
    (22:00 to 07:00 is `quiet_start=1320`, `quiet_end=420`); equal start and end is an EMPTY window,
    never all day. During quiet hours an alert to this phone is skipped and recorded as skipped in the
    delivery log; every other destination still receives it.

    Args:
        device_id (UUID):
        org_id (UUID | Unset):
        body (UpdatePushDeviceBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PushDevice
    """

    return (
        await asyncio_detailed(
            device_id=device_id,
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
