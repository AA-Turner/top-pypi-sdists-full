from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.data_retention_policy import DataRetentionPolicy
from ...models.error import Error
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/data-retention",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> DataRetentionPolicy | Error | None:
    if response.status_code == 200:
        response_200 = DataRetentionPolicy.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[DataRetentionPolicy | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[DataRetentionPolicy | Error]:
    """How long runtime detections and deleted-site evidence are kept.

     The live retention windows (Q72, owner D27): Falco runtime detections at warning and above, notice-
    level detections (heartbeats, stock noise; Loki keeps every event anyway), and the evidence about a
    deleted site (abuse reports, link placements) that is kept after the site's data is destroyed.
    Values are read through the same clamp the sweeps use. `configured` says whether they were chosen or
    are the defaults.

    Requires staff `hosting.security.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DataRetentionPolicy | Error]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> DataRetentionPolicy | Error | None:
    """How long runtime detections and deleted-site evidence are kept.

     The live retention windows (Q72, owner D27): Falco runtime detections at warning and above, notice-
    level detections (heartbeats, stock noise; Loki keeps every event anyway), and the evidence about a
    deleted site (abuse reports, link placements) that is kept after the site's data is destroyed.
    Values are read through the same clamp the sweeps use. `configured` says whether they were chosen or
    are the defaults.

    Requires staff `hosting.security.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DataRetentionPolicy | Error
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[DataRetentionPolicy | Error]:
    """How long runtime detections and deleted-site evidence are kept.

     The live retention windows (Q72, owner D27): Falco runtime detections at warning and above, notice-
    level detections (heartbeats, stock noise; Loki keeps every event anyway), and the evidence about a
    deleted site (abuse reports, link placements) that is kept after the site's data is destroyed.
    Values are read through the same clamp the sweeps use. `configured` says whether they were chosen or
    are the defaults.

    Requires staff `hosting.security.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DataRetentionPolicy | Error]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> DataRetentionPolicy | Error | None:
    """How long runtime detections and deleted-site evidence are kept.

     The live retention windows (Q72, owner D27): Falco runtime detections at warning and above, notice-
    level detections (heartbeats, stock noise; Loki keeps every event anyway), and the evidence about a
    deleted site (abuse reports, link placements) that is kept after the site's data is destroyed.
    Values are read through the same clamp the sweeps use. `configured` says whether they were chosen or
    are the defaults.

    Requires staff `hosting.security.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DataRetentionPolicy | Error
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
