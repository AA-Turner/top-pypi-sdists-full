from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.test_container_alerts_response_200 import TestContainerAlertsResponse200
from ...types import Response


def _get_kwargs(
    app_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/containers/{app_id}/alerts/test".format(
            app_id=quote(str(app_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | TestContainerAlertsResponse200 | None:
    if response.status_code == 200:
        response_200 = TestContainerAlertsResponse200.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | TestContainerAlertsResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | TestContainerAlertsResponse200]:
    """Send a test message to each channel this app alerts.

     ZDQ-06c. Gated on `hosting.deploy.manage`. Posts one test message to each verified Slack, Discord,
    Telegram or webhook destination this app alerts (its listed ones, or every verified one when none is
    listed), at most 10. A destination that refused is a row with `ok: false` and our own text, never a
    5xx. `429 TOO_SOON` within 10 seconds of the last press.

    Args:
        app_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TestContainerAlertsResponse200]
    """

    kwargs = _get_kwargs(
        app_id=app_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | TestContainerAlertsResponse200 | None:
    """Send a test message to each channel this app alerts.

     ZDQ-06c. Gated on `hosting.deploy.manage`. Posts one test message to each verified Slack, Discord,
    Telegram or webhook destination this app alerts (its listed ones, or every verified one when none is
    listed), at most 10. A destination that refused is a row with `ok: false` and our own text, never a
    5xx. `429 TOO_SOON` within 10 seconds of the last press.

    Args:
        app_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TestContainerAlertsResponse200
    """

    return sync_detailed(
        app_id=app_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | TestContainerAlertsResponse200]:
    """Send a test message to each channel this app alerts.

     ZDQ-06c. Gated on `hosting.deploy.manage`. Posts one test message to each verified Slack, Discord,
    Telegram or webhook destination this app alerts (its listed ones, or every verified one when none is
    listed), at most 10. A destination that refused is a row with `ok: false` and our own text, never a
    5xx. `429 TOO_SOON` within 10 seconds of the last press.

    Args:
        app_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TestContainerAlertsResponse200]
    """

    kwargs = _get_kwargs(
        app_id=app_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | TestContainerAlertsResponse200 | None:
    """Send a test message to each channel this app alerts.

     ZDQ-06c. Gated on `hosting.deploy.manage`. Posts one test message to each verified Slack, Discord,
    Telegram or webhook destination this app alerts (its listed ones, or every verified one when none is
    listed), at most 10. A destination that refused is a row with `ok: false` and our own text, never a
    5xx. `429 TOO_SOON` within 10 seconds of the last press.

    Args:
        app_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TestContainerAlertsResponse200
    """

    return (
        await asyncio_detailed(
            app_id=app_id,
            client=client,
        )
    ).parsed
