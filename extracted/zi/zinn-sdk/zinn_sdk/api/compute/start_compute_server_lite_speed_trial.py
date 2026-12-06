from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.compute_server_lite_speed_trial import ComputeServerLiteSpeedTrial
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    server_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/compute/servers/{server_id}/litespeed-trial".format(
            server_id=quote(str(server_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ComputeServerLiteSpeedTrial | Error | None:
    if response.status_code == 202:
        response_202 = ComputeServerLiteSpeedTrial.from_dict(response.json())

        return response_202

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ComputeServerLiteSpeedTrial | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[ComputeServerLiteSpeedTrial | Error]:
    """Start the LiteSpeed Enterprise free trial on one of your servers.

     CP-LSWS r14. Records the trial (price 0, no seat), starts the switch to LiteSpeed Enterprise for
    every site on the server and the timer that ends it after 15 days. Buying LiteSpeed Enterprise
    before then converts the trial into the paid add-on and the end does nothing. `409` with a
    `refusal.compute.lswsTrial*` key when it cannot start; nothing is recorded then. `503` when the work
    could not be queued. Audited as `compute.lsws_trial.started`. Requires `sites.restart`; `404` for a
    server that is not the caller's.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeServerLiteSpeedTrial | Error]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> ComputeServerLiteSpeedTrial | Error | None:
    """Start the LiteSpeed Enterprise free trial on one of your servers.

     CP-LSWS r14. Records the trial (price 0, no seat), starts the switch to LiteSpeed Enterprise for
    every site on the server and the timer that ends it after 15 days. Buying LiteSpeed Enterprise
    before then converts the trial into the paid add-on and the end does nothing. `409` with a
    `refusal.compute.lswsTrial*` key when it cannot start; nothing is recorded then. `503` when the work
    could not be queued. Audited as `compute.lsws_trial.started`. Requires `sites.restart`; `404` for a
    server that is not the caller's.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeServerLiteSpeedTrial | Error
    """

    return sync_detailed(
        server_id=server_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[ComputeServerLiteSpeedTrial | Error]:
    """Start the LiteSpeed Enterprise free trial on one of your servers.

     CP-LSWS r14. Records the trial (price 0, no seat), starts the switch to LiteSpeed Enterprise for
    every site on the server and the timer that ends it after 15 days. Buying LiteSpeed Enterprise
    before then converts the trial into the paid add-on and the end does nothing. `409` with a
    `refusal.compute.lswsTrial*` key when it cannot start; nothing is recorded then. `503` when the work
    could not be queued. Audited as `compute.lsws_trial.started`. Requires `sites.restart`; `404` for a
    server that is not the caller's.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeServerLiteSpeedTrial | Error]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> ComputeServerLiteSpeedTrial | Error | None:
    """Start the LiteSpeed Enterprise free trial on one of your servers.

     CP-LSWS r14. Records the trial (price 0, no seat), starts the switch to LiteSpeed Enterprise for
    every site on the server and the timer that ends it after 15 days. Buying LiteSpeed Enterprise
    before then converts the trial into the paid add-on and the end does nothing. `409` with a
    `refusal.compute.lswsTrial*` key when it cannot start; nothing is recorded then. `503` when the work
    could not be queued. Audited as `compute.lsws_trial.started`. Requires `sites.restart`; `404` for a
    server that is not the caller's.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeServerLiteSpeedTrial | Error
    """

    return (
        await asyncio_detailed(
            server_id=server_id,
            client=client,
        )
    ).parsed
