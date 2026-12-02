from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.rival_patch import RivalPatch
from ...models.update_rival_response_200 import UpdateRivalResponse200
from ...types import Response


def _get_kwargs(
    rival_id: UUID,
    *,
    body: RivalPatch,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/admin/rivals/{rival_id}".format(
            rival_id=quote(str(rival_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | UpdateRivalResponse200 | None:
    if response.status_code == 200:
        response_200 = UpdateRivalResponse200.from_dict(response.json())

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

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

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
) -> Response[Error | UpdateRivalResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    rival_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: RivalPatch,
) -> Response[Error | UpdateRivalResponse200]:
    """Edit, pause or resume a watched rival (staff).

     Any subset of the editable fields; `active: false` pauses the rival (listed, not read). Requires
    staff + `wpplugins.publish`. Audit-logged as `rival.updated` with each changed field's old and new
    value.

    Args:
        rival_id (UUID):
        body (RivalPatch): Any subset of `RivalWrite`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | UpdateRivalResponse200]
    """

    kwargs = _get_kwargs(
        rival_id=rival_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    rival_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: RivalPatch,
) -> Error | UpdateRivalResponse200 | None:
    """Edit, pause or resume a watched rival (staff).

     Any subset of the editable fields; `active: false` pauses the rival (listed, not read). Requires
    staff + `wpplugins.publish`. Audit-logged as `rival.updated` with each changed field's old and new
    value.

    Args:
        rival_id (UUID):
        body (RivalPatch): Any subset of `RivalWrite`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | UpdateRivalResponse200
    """

    return sync_detailed(
        rival_id=rival_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    rival_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: RivalPatch,
) -> Response[Error | UpdateRivalResponse200]:
    """Edit, pause or resume a watched rival (staff).

     Any subset of the editable fields; `active: false` pauses the rival (listed, not read). Requires
    staff + `wpplugins.publish`. Audit-logged as `rival.updated` with each changed field's old and new
    value.

    Args:
        rival_id (UUID):
        body (RivalPatch): Any subset of `RivalWrite`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | UpdateRivalResponse200]
    """

    kwargs = _get_kwargs(
        rival_id=rival_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    rival_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: RivalPatch,
) -> Error | UpdateRivalResponse200 | None:
    """Edit, pause or resume a watched rival (staff).

     Any subset of the editable fields; `active: false` pauses the rival (listed, not read). Requires
    staff + `wpplugins.publish`. Audit-logged as `rival.updated` with each changed field's old and new
    value.

    Args:
        rival_id (UUID):
        body (RivalPatch): Any subset of `RivalWrite`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | UpdateRivalResponse200
    """

    return (
        await asyncio_detailed(
            rival_id=rival_id,
            client=client,
            body=body,
        )
    ).parsed
