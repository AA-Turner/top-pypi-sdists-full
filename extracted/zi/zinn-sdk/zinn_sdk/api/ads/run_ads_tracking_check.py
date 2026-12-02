from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.run_ads_tracking_check_body import RunAdsTrackingCheckBody
from ...models.run_ads_tracking_check_response_202 import RunAdsTrackingCheckResponse202
from ...models.run_ads_tracking_check_response_503 import RunAdsTrackingCheckResponse503
from ...types import UNSET, Response, Unset


def _get_kwargs(
    connection_id: UUID,
    *,
    body: RunAdsTrackingCheckBody | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/connections/{connection_id}/tracking/check".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | RunAdsTrackingCheckResponse202 | RunAdsTrackingCheckResponse503 | None:
    if response.status_code == 202:
        response_202 = RunAdsTrackingCheckResponse202.from_dict(response.json())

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

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if response.status_code == 503:
        response_503 = RunAdsTrackingCheckResponse503.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | RunAdsTrackingCheckResponse202 | RunAdsTrackingCheckResponse503]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: RunAdsTrackingCheckBody | Unset = UNSET,
) -> Response[Error | RunAdsTrackingCheckResponse202 | RunAdsTrackingCheckResponse503]:
    """Run the tracking check and the recovery upload now (a Temporal workflow).

     Gated on `ads.manage`; audit action `ads.tracking_check`. The same step the daily per-connection job
    runs before every audit; twice in one minute is one run. `recovery_mode: validate` checks the upload
    at the network and keeps nothing (a network with no validate-only mode is checked locally and sent
    nothing). `503` when the workflow could not be started.

    Args:
        connection_id (UUID):
        body (RunAdsTrackingCheckBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RunAdsTrackingCheckResponse202 | RunAdsTrackingCheckResponse503]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: RunAdsTrackingCheckBody | Unset = UNSET,
) -> Error | RunAdsTrackingCheckResponse202 | RunAdsTrackingCheckResponse503 | None:
    """Run the tracking check and the recovery upload now (a Temporal workflow).

     Gated on `ads.manage`; audit action `ads.tracking_check`. The same step the daily per-connection job
    runs before every audit; twice in one minute is one run. `recovery_mode: validate` checks the upload
    at the network and keeps nothing (a network with no validate-only mode is checked locally and sent
    nothing). `503` when the workflow could not be started.

    Args:
        connection_id (UUID):
        body (RunAdsTrackingCheckBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RunAdsTrackingCheckResponse202 | RunAdsTrackingCheckResponse503
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: RunAdsTrackingCheckBody | Unset = UNSET,
) -> Response[Error | RunAdsTrackingCheckResponse202 | RunAdsTrackingCheckResponse503]:
    """Run the tracking check and the recovery upload now (a Temporal workflow).

     Gated on `ads.manage`; audit action `ads.tracking_check`. The same step the daily per-connection job
    runs before every audit; twice in one minute is one run. `recovery_mode: validate` checks the upload
    at the network and keeps nothing (a network with no validate-only mode is checked locally and sent
    nothing). `503` when the workflow could not be started.

    Args:
        connection_id (UUID):
        body (RunAdsTrackingCheckBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RunAdsTrackingCheckResponse202 | RunAdsTrackingCheckResponse503]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: RunAdsTrackingCheckBody | Unset = UNSET,
) -> Error | RunAdsTrackingCheckResponse202 | RunAdsTrackingCheckResponse503 | None:
    """Run the tracking check and the recovery upload now (a Temporal workflow).

     Gated on `ads.manage`; audit action `ads.tracking_check`. The same step the daily per-connection job
    runs before every audit; twice in one minute is one run. `recovery_mode: validate` checks the upload
    at the network and keeps nothing (a network with no validate-only mode is checked locally and sent
    nothing). `503` when the workflow could not be started.

    Args:
        connection_id (UUID):
        body (RunAdsTrackingCheckBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RunAdsTrackingCheckResponse202 | RunAdsTrackingCheckResponse503
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
            body=body,
        )
    ).parsed
