from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.deindex_responder import DeindexResponder
from ...models.deindex_responder_update import DeindexResponderUpdate
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    group_id: UUID,
    *,
    body: DeindexResponderUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/site-groups/{group_id}/deindex-responder".format(
            group_id=quote(str(group_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> DeindexResponder | Error | None:
    if response.status_code == 200:
        response_200 = DeindexResponder.from_dict(response.json())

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

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[DeindexResponder | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    group_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: DeindexResponderUpdate,
) -> Response[DeindexResponder | Error]:
    """Switch the Deindex Responder on or off for one network.

     Audit-logged (`site_group.deindex_responder_switched`). Gated on `sites.groups.manage`.

    Args:
        group_id (UUID):
        body (DeindexResponderUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DeindexResponder | Error]
    """

    kwargs = _get_kwargs(
        group_id=group_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    group_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: DeindexResponderUpdate,
) -> DeindexResponder | Error | None:
    """Switch the Deindex Responder on or off for one network.

     Audit-logged (`site_group.deindex_responder_switched`). Gated on `sites.groups.manage`.

    Args:
        group_id (UUID):
        body (DeindexResponderUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DeindexResponder | Error
    """

    return sync_detailed(
        group_id=group_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    group_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: DeindexResponderUpdate,
) -> Response[DeindexResponder | Error]:
    """Switch the Deindex Responder on or off for one network.

     Audit-logged (`site_group.deindex_responder_switched`). Gated on `sites.groups.manage`.

    Args:
        group_id (UUID):
        body (DeindexResponderUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DeindexResponder | Error]
    """

    kwargs = _get_kwargs(
        group_id=group_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    group_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: DeindexResponderUpdate,
) -> DeindexResponder | Error | None:
    """Switch the Deindex Responder on or off for one network.

     Audit-logged (`site_group.deindex_responder_switched`). Gated on `sites.groups.manage`.

    Args:
        group_id (UUID):
        body (DeindexResponderUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DeindexResponder | Error
    """

    return (
        await asyncio_detailed(
            group_id=group_id,
            client=client,
            body=body,
        )
    ).parsed
