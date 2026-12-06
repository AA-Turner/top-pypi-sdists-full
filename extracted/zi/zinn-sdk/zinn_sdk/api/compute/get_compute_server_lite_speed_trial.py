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
        "method": "get",
        "url": "/v1/compute/servers/{server_id}/litespeed-trial".format(
            server_id=quote(str(server_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ComputeServerLiteSpeedTrial | Error | None:
    if response.status_code == 200:
        response_200 = ComputeServerLiteSpeedTrial.from_dict(response.json())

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
    """Whether a LiteSpeed Enterprise free trial can start on one of your servers.

     CP-LSWS r14. A 15-day LiteSpeed Enterprise free trial on a server the Zinn® panel runs on
    OpenLiteSpeed: no charge, no licence bought (the vendor's own one-per-server trial key), and it ends
    by itself, putting the server back on OpenLiteSpeed and e-mailing the customer. `available` is false
    with a `refusal` key when it cannot start (one of `refusal.compute.lswsTrialNotOwnServer`,
    `lswsTrialNotOffered`, `lswsTrialNotOnOpenLiteSpeed`, `lswsTrialAlreadyEnterprise`,
    `lswsTrialAlreadyUsed`). `notice.sites` is the number of sites the switch moves: the dashboard shows
    it before the customer starts. `active` and `trial_ends_at` describe a running trial. Requires
    `sites.view`; `404` for a server that is not the caller's.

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
    """Whether a LiteSpeed Enterprise free trial can start on one of your servers.

     CP-LSWS r14. A 15-day LiteSpeed Enterprise free trial on a server the Zinn® panel runs on
    OpenLiteSpeed: no charge, no licence bought (the vendor's own one-per-server trial key), and it ends
    by itself, putting the server back on OpenLiteSpeed and e-mailing the customer. `available` is false
    with a `refusal` key when it cannot start (one of `refusal.compute.lswsTrialNotOwnServer`,
    `lswsTrialNotOffered`, `lswsTrialNotOnOpenLiteSpeed`, `lswsTrialAlreadyEnterprise`,
    `lswsTrialAlreadyUsed`). `notice.sites` is the number of sites the switch moves: the dashboard shows
    it before the customer starts. `active` and `trial_ends_at` describe a running trial. Requires
    `sites.view`; `404` for a server that is not the caller's.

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
    """Whether a LiteSpeed Enterprise free trial can start on one of your servers.

     CP-LSWS r14. A 15-day LiteSpeed Enterprise free trial on a server the Zinn® panel runs on
    OpenLiteSpeed: no charge, no licence bought (the vendor's own one-per-server trial key), and it ends
    by itself, putting the server back on OpenLiteSpeed and e-mailing the customer. `available` is false
    with a `refusal` key when it cannot start (one of `refusal.compute.lswsTrialNotOwnServer`,
    `lswsTrialNotOffered`, `lswsTrialNotOnOpenLiteSpeed`, `lswsTrialAlreadyEnterprise`,
    `lswsTrialAlreadyUsed`). `notice.sites` is the number of sites the switch moves: the dashboard shows
    it before the customer starts. `active` and `trial_ends_at` describe a running trial. Requires
    `sites.view`; `404` for a server that is not the caller's.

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
    """Whether a LiteSpeed Enterprise free trial can start on one of your servers.

     CP-LSWS r14. A 15-day LiteSpeed Enterprise free trial on a server the Zinn® panel runs on
    OpenLiteSpeed: no charge, no licence bought (the vendor's own one-per-server trial key), and it ends
    by itself, putting the server back on OpenLiteSpeed and e-mailing the customer. `available` is false
    with a `refusal` key when it cannot start (one of `refusal.compute.lswsTrialNotOwnServer`,
    `lswsTrialNotOffered`, `lswsTrialNotOnOpenLiteSpeed`, `lswsTrialAlreadyEnterprise`,
    `lswsTrialAlreadyUsed`). `notice.sites` is the number of sites the switch moves: the dashboard shows
    it before the customer starts. `active` and `trial_ends_at` describe a running trial. Requires
    `sites.view`; `404` for a server that is not the caller's.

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
