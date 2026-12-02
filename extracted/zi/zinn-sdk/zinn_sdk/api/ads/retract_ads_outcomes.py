from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_outcomes_retracted import AdsOutcomesRetracted
from ...models.error import Error
from ...models.retract_ads_outcomes_body import RetractAdsOutcomesBody
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
    *,
    body: RetractAdsOutcomesBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/connections/{connection_id}/outcomes/retractions".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdsOutcomesRetracted | Error | None:
    if response.status_code == 200:
        response_200 = AdsOutcomesRetracted.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AdsOutcomesRetracted | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient,
    body: RetractAdsOutcomesBody,
) -> Response[AdsOutcomesRetracted | Error]:
    """Withdraw outcomes you sent, by your own id (a full refund).

     Gated on `ads.manage` or `ads.outcomes.write` (KEYSCOPE — exact-org, see `sendAdsOutcomes`); audit
    action `ads.outcomes_retracted`. Up to 500 per request. Each `(kind, external_ref)` is treated
    exactly like a sale refunded in full (za-122): one not uploaded yet is never uploaded (`withheld`);
    one already uploaded gets ONE retraction, which the next upload run sends to the network as a
    conversion adjustment (`retracted`; the run is started now when any was). Idempotent: an outcome
    withdrawn before, or refunded by its checkout provider, is `already`; an id this connection never
    received is `not_found`. The adjustment's progress shows on `listAdsTrackingEvents`. Nothing is
    charged. Open to a ChatGPT Ads account too (za-320, the outcomes its truth check compares): it takes
    no upload from us, so they are `withheld` and nothing is sent.

    Args:
        connection_id (UUID):
        body (RetractAdsOutcomesBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsOutcomesRetracted | Error]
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
    client: AuthenticatedClient,
    body: RetractAdsOutcomesBody,
) -> AdsOutcomesRetracted | Error | None:
    """Withdraw outcomes you sent, by your own id (a full refund).

     Gated on `ads.manage` or `ads.outcomes.write` (KEYSCOPE — exact-org, see `sendAdsOutcomes`); audit
    action `ads.outcomes_retracted`. Up to 500 per request. Each `(kind, external_ref)` is treated
    exactly like a sale refunded in full (za-122): one not uploaded yet is never uploaded (`withheld`);
    one already uploaded gets ONE retraction, which the next upload run sends to the network as a
    conversion adjustment (`retracted`; the run is started now when any was). Idempotent: an outcome
    withdrawn before, or refunded by its checkout provider, is `already`; an id this connection never
    received is `not_found`. The adjustment's progress shows on `listAdsTrackingEvents`. Nothing is
    charged. Open to a ChatGPT Ads account too (za-320, the outcomes its truth check compares): it takes
    no upload from us, so they are `withheld` and nothing is sent.

    Args:
        connection_id (UUID):
        body (RetractAdsOutcomesBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsOutcomesRetracted | Error
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient,
    body: RetractAdsOutcomesBody,
) -> Response[AdsOutcomesRetracted | Error]:
    """Withdraw outcomes you sent, by your own id (a full refund).

     Gated on `ads.manage` or `ads.outcomes.write` (KEYSCOPE — exact-org, see `sendAdsOutcomes`); audit
    action `ads.outcomes_retracted`. Up to 500 per request. Each `(kind, external_ref)` is treated
    exactly like a sale refunded in full (za-122): one not uploaded yet is never uploaded (`withheld`);
    one already uploaded gets ONE retraction, which the next upload run sends to the network as a
    conversion adjustment (`retracted`; the run is started now when any was). Idempotent: an outcome
    withdrawn before, or refunded by its checkout provider, is `already`; an id this connection never
    received is `not_found`. The adjustment's progress shows on `listAdsTrackingEvents`. Nothing is
    charged. Open to a ChatGPT Ads account too (za-320, the outcomes its truth check compares): it takes
    no upload from us, so they are `withheld` and nothing is sent.

    Args:
        connection_id (UUID):
        body (RetractAdsOutcomesBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsOutcomesRetracted | Error]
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
    client: AuthenticatedClient,
    body: RetractAdsOutcomesBody,
) -> AdsOutcomesRetracted | Error | None:
    """Withdraw outcomes you sent, by your own id (a full refund).

     Gated on `ads.manage` or `ads.outcomes.write` (KEYSCOPE — exact-org, see `sendAdsOutcomes`); audit
    action `ads.outcomes_retracted`. Up to 500 per request. Each `(kind, external_ref)` is treated
    exactly like a sale refunded in full (za-122): one not uploaded yet is never uploaded (`withheld`);
    one already uploaded gets ONE retraction, which the next upload run sends to the network as a
    conversion adjustment (`retracted`; the run is started now when any was). Idempotent: an outcome
    withdrawn before, or refunded by its checkout provider, is `already`; an id this connection never
    received is `not_found`. The adjustment's progress shows on `listAdsTrackingEvents`. Nothing is
    charged. Open to a ChatGPT Ads account too (za-320, the outcomes its truth check compares): it takes
    no upload from us, so they are `withheld` and nothing is sent.

    Args:
        connection_id (UUID):
        body (RetractAdsOutcomesBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsOutcomesRetracted | Error
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
            body=body,
        )
    ).parsed
