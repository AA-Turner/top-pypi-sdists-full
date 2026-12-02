from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.test_push_device_response_200 import TestPushDeviceResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    device_id: UUID,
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
        "method": "post",
        "url": "/v1/me/push-devices/{device_id}/test".format(
            device_id=quote(str(device_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | TestPushDeviceResponse200 | None:
    if response.status_code == 200:
        response_200 = TestPushDeviceResponse200.from_dict(response.json())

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


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | TestPushDeviceResponse200]:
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
    org_id: UUID | Unset = UNSET,
) -> Response[Error | TestPushDeviceResponse200]:
    """Send a real test alert to this phone now.

     Ignores quiet hours (the customer asked for it). A failure is returned as `sent=false` with its
    class, not as an error status; if the push service says the app is gone from the phone, the phone is
    removed (`removed=true`).

    Args:
        device_id (UUID):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TestPushDeviceResponse200]
    """

    kwargs = _get_kwargs(
        device_id=device_id,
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
    org_id: UUID | Unset = UNSET,
) -> Error | TestPushDeviceResponse200 | None:
    """Send a real test alert to this phone now.

     Ignores quiet hours (the customer asked for it). A failure is returned as `sent=false` with its
    class, not as an error status; if the push service says the app is gone from the phone, the phone is
    removed (`removed=true`).

    Args:
        device_id (UUID):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TestPushDeviceResponse200
    """

    return sync_detailed(
        device_id=device_id,
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    device_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | TestPushDeviceResponse200]:
    """Send a real test alert to this phone now.

     Ignores quiet hours (the customer asked for it). A failure is returned as `sent=false` with its
    class, not as an error status; if the push service says the app is gone from the phone, the phone is
    removed (`removed=true`).

    Args:
        device_id (UUID):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TestPushDeviceResponse200]
    """

    kwargs = _get_kwargs(
        device_id=device_id,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    device_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Error | TestPushDeviceResponse200 | None:
    """Send a real test alert to this phone now.

     Ignores quiet hours (the customer asked for it). A failure is returned as `sent=false` with its
    class, not as an error status; if the push service says the app is gone from the phone, the phone is
    removed (`removed=true`).

    Args:
        device_id (UUID):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TestPushDeviceResponse200
    """

    return (
        await asyncio_detailed(
            device_id=device_id,
            client=client,
            org_id=org_id,
        )
    ).parsed
