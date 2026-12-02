from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.queue_ads_conversion_setup_body import QueueAdsConversionSetupBody
from ...models.queue_ads_conversion_setup_response_202 import QueueAdsConversionSetupResponse202
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
    *,
    body: QueueAdsConversionSetupBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/connections/{connection_id}/conversion-setup/queue".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | QueueAdsConversionSetupResponse202 | None:
    if response.status_code == 202:
        response_202 = QueueAdsConversionSetupResponse202.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | QueueAdsConversionSetupResponse202]:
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
    body: QueueAdsConversionSetupBody,
) -> Response[Error | QueueAdsConversionSetupResponse202]:
    """Queue one approve-first change — import the chosen GA4 key events, or create the upload action.

     Gated on `ads.manage`; audit-logged (`ads.conversion_setup_queued`). Nothing is sent to the network:
    the change waits in the connection's change queue for a person to approve it. `ga4_import` sets the
    chosen key events `ENABLED`, primary when the method is `ga4` and secondary when it is `server` (so
    a sale is never counted twice). `upload_action` creates the `UPLOAD_CLICKS` action (Google) or
    offline goal (Microsoft) the server-side upload reports into. Asking again returns the change
    already waiting.

    Args:
        connection_id (UUID):
        body (QueueAdsConversionSetupBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | QueueAdsConversionSetupResponse202]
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
    body: QueueAdsConversionSetupBody,
) -> Error | QueueAdsConversionSetupResponse202 | None:
    """Queue one approve-first change — import the chosen GA4 key events, or create the upload action.

     Gated on `ads.manage`; audit-logged (`ads.conversion_setup_queued`). Nothing is sent to the network:
    the change waits in the connection's change queue for a person to approve it. `ga4_import` sets the
    chosen key events `ENABLED`, primary when the method is `ga4` and secondary when it is `server` (so
    a sale is never counted twice). `upload_action` creates the `UPLOAD_CLICKS` action (Google) or
    offline goal (Microsoft) the server-side upload reports into. Asking again returns the change
    already waiting.

    Args:
        connection_id (UUID):
        body (QueueAdsConversionSetupBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | QueueAdsConversionSetupResponse202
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
    body: QueueAdsConversionSetupBody,
) -> Response[Error | QueueAdsConversionSetupResponse202]:
    """Queue one approve-first change — import the chosen GA4 key events, or create the upload action.

     Gated on `ads.manage`; audit-logged (`ads.conversion_setup_queued`). Nothing is sent to the network:
    the change waits in the connection's change queue for a person to approve it. `ga4_import` sets the
    chosen key events `ENABLED`, primary when the method is `ga4` and secondary when it is `server` (so
    a sale is never counted twice). `upload_action` creates the `UPLOAD_CLICKS` action (Google) or
    offline goal (Microsoft) the server-side upload reports into. Asking again returns the change
    already waiting.

    Args:
        connection_id (UUID):
        body (QueueAdsConversionSetupBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | QueueAdsConversionSetupResponse202]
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
    body: QueueAdsConversionSetupBody,
) -> Error | QueueAdsConversionSetupResponse202 | None:
    """Queue one approve-first change — import the chosen GA4 key events, or create the upload action.

     Gated on `ads.manage`; audit-logged (`ads.conversion_setup_queued`). Nothing is sent to the network:
    the change waits in the connection's change queue for a person to approve it. `ga4_import` sets the
    chosen key events `ENABLED`, primary when the method is `ga4` and secondary when it is `server` (so
    a sale is never counted twice). `upload_action` creates the `UPLOAD_CLICKS` action (Google) or
    offline goal (Microsoft) the server-side upload reports into. Asking again returns the change
    already waiting.

    Args:
        connection_id (UUID):
        body (QueueAdsConversionSetupBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | QueueAdsConversionSetupResponse202
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
            body=body,
        )
    ).parsed
