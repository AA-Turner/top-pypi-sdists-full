from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.send_ads_tracking_hub_reddit_test_event_body import SendAdsTrackingHubRedditTestEventBody
from ...models.send_ads_tracking_hub_reddit_test_event_response_200 import SendAdsTrackingHubRedditTestEventResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: SendAdsTrackingHubRedditTestEventBody,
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
        "method": "post",
        "url": "/v1/ads/tracking-hub/reddit-test-event",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SendAdsTrackingHubRedditTestEventResponse200 | None:
    if response.status_code == 200:
        response_200 = SendAdsTrackingHubRedditTestEventResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SendAdsTrackingHubRedditTestEventResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SendAdsTrackingHubRedditTestEventBody,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | SendAdsTrackingHubRedditTestEventResponse200]:
    """Send ONE Reddit Conversions API test event (Lead or Purchase) for your organisation.

     Gated on `ads.manage`, for the platform organisation only (`reddit_capi` is house-only; any other
    organisation is refused `badKeyKind`); audit-logged (`ads.reddit_capi_test_event`). The event
    carries Reddit's `test_id` (from Vault, beside the house token), so it appears on Reddit's test-
    events page only and is never counted as a conversion. A Purchase uses the organisation's latest
    paid invoice amount, or a synthetic 1.00 USD when it has none: nothing is ever charged. Recorded as
    the organisation's `test` outbox row (the hub status counts it).

    Args:
        org_id (UUID | Unset):
        body (SendAdsTrackingHubRedditTestEventBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SendAdsTrackingHubRedditTestEventResponse200]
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
    body: SendAdsTrackingHubRedditTestEventBody,
    org_id: UUID | Unset = UNSET,
) -> Error | SendAdsTrackingHubRedditTestEventResponse200 | None:
    """Send ONE Reddit Conversions API test event (Lead or Purchase) for your organisation.

     Gated on `ads.manage`, for the platform organisation only (`reddit_capi` is house-only; any other
    organisation is refused `badKeyKind`); audit-logged (`ads.reddit_capi_test_event`). The event
    carries Reddit's `test_id` (from Vault, beside the house token), so it appears on Reddit's test-
    events page only and is never counted as a conversion. A Purchase uses the organisation's latest
    paid invoice amount, or a synthetic 1.00 USD when it has none: nothing is ever charged. Recorded as
    the organisation's `test` outbox row (the hub status counts it).

    Args:
        org_id (UUID | Unset):
        body (SendAdsTrackingHubRedditTestEventBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SendAdsTrackingHubRedditTestEventResponse200
    """

    return sync_detailed(
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SendAdsTrackingHubRedditTestEventBody,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | SendAdsTrackingHubRedditTestEventResponse200]:
    """Send ONE Reddit Conversions API test event (Lead or Purchase) for your organisation.

     Gated on `ads.manage`, for the platform organisation only (`reddit_capi` is house-only; any other
    organisation is refused `badKeyKind`); audit-logged (`ads.reddit_capi_test_event`). The event
    carries Reddit's `test_id` (from Vault, beside the house token), so it appears on Reddit's test-
    events page only and is never counted as a conversion. A Purchase uses the organisation's latest
    paid invoice amount, or a synthetic 1.00 USD when it has none: nothing is ever charged. Recorded as
    the organisation's `test` outbox row (the hub status counts it).

    Args:
        org_id (UUID | Unset):
        body (SendAdsTrackingHubRedditTestEventBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SendAdsTrackingHubRedditTestEventResponse200]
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
    body: SendAdsTrackingHubRedditTestEventBody,
    org_id: UUID | Unset = UNSET,
) -> Error | SendAdsTrackingHubRedditTestEventResponse200 | None:
    """Send ONE Reddit Conversions API test event (Lead or Purchase) for your organisation.

     Gated on `ads.manage`, for the platform organisation only (`reddit_capi` is house-only; any other
    organisation is refused `badKeyKind`); audit-logged (`ads.reddit_capi_test_event`). The event
    carries Reddit's `test_id` (from Vault, beside the house token), so it appears on Reddit's test-
    events page only and is never counted as a conversion. A Purchase uses the organisation's latest
    paid invoice amount, or a synthetic 1.00 USD when it has none: nothing is ever charged. Recorded as
    the organisation's `test` outbox row (the hub status counts it).

    Args:
        org_id (UUID | Unset):
        body (SendAdsTrackingHubRedditTestEventBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SendAdsTrackingHubRedditTestEventResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
