from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.update_notification_routes_body import UpdateNotificationRoutesBody
from ...models.update_notification_routes_response_200 import UpdateNotificationRoutesResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: UpdateNotificationRoutesBody,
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
        "url": "/v1/notification-routes",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | UpdateNotificationRoutesResponse200 | None:
    if response.status_code == 200:
        response_200 = UpdateNotificationRoutesResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | UpdateNotificationRoutesResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: UpdateNotificationRoutesBody,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | UpdateNotificationRoutesResponse200]:
    """Turn a notification topic on or off for one destination.

     Flips cells of the matrix. `enabled: true` DELETES the stored deviation, returning the cell to the
    default; `enabled: false` writes one. Keeping a true row would make "on" mean two different stored
    states and the grid would drift. A destination of the whole organisation needs `org.update`; one
    such cell without it refuses the whole request.

    Args:
        org_id (UUID | Unset):
        body (UpdateNotificationRoutesBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | UpdateNotificationRoutesResponse200]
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
    body: UpdateNotificationRoutesBody,
    org_id: UUID | Unset = UNSET,
) -> Error | UpdateNotificationRoutesResponse200 | None:
    """Turn a notification topic on or off for one destination.

     Flips cells of the matrix. `enabled: true` DELETES the stored deviation, returning the cell to the
    default; `enabled: false` writes one. Keeping a true row would make "on" mean two different stored
    states and the grid would drift. A destination of the whole organisation needs `org.update`; one
    such cell without it refuses the whole request.

    Args:
        org_id (UUID | Unset):
        body (UpdateNotificationRoutesBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | UpdateNotificationRoutesResponse200
    """

    return sync_detailed(
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: UpdateNotificationRoutesBody,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | UpdateNotificationRoutesResponse200]:
    """Turn a notification topic on or off for one destination.

     Flips cells of the matrix. `enabled: true` DELETES the stored deviation, returning the cell to the
    default; `enabled: false` writes one. Keeping a true row would make "on" mean two different stored
    states and the grid would drift. A destination of the whole organisation needs `org.update`; one
    such cell without it refuses the whole request.

    Args:
        org_id (UUID | Unset):
        body (UpdateNotificationRoutesBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | UpdateNotificationRoutesResponse200]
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
    body: UpdateNotificationRoutesBody,
    org_id: UUID | Unset = UNSET,
) -> Error | UpdateNotificationRoutesResponse200 | None:
    """Turn a notification topic on or off for one destination.

     Flips cells of the matrix. `enabled: true` DELETES the stored deviation, returning the cell to the
    default; `enabled: false` writes one. Keeping a true row would make "on" mean two different stored
    states and the grid would drift. A destination of the whole organisation needs `org.update`; one
    such cell without it refuses the whole request.

    Args:
        org_id (UUID | Unset):
        body (UpdateNotificationRoutesBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | UpdateNotificationRoutesResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
