from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_outcomes_ingested import AdsOutcomesIngested
from ...models.error import Error
from ...models.send_ads_outcomes_body import SendAdsOutcomesBody
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
    *,
    body: SendAdsOutcomesBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/connections/{connection_id}/outcomes".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdsOutcomesIngested | Error | None:
    if response.status_code == 200:
        response_200 = AdsOutcomesIngested.from_dict(response.json())

        return response_200

    if response.status_code == 201:
        response_201 = AdsOutcomesIngested.from_dict(response.json())

        return response_201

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
) -> Response[AdsOutcomesIngested | Error]:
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
    body: SendAdsOutcomesBody,
) -> Response[AdsOutcomesIngested | Error]:
    """The events API — send real outcomes (sales, trials, leads, sign-ups).

     Gated on `ads.manage` or `ads.outcomes.write` (KEYSCOPE — the narrow site-server key: exact-org,
    never inherited by a sub-account, accepted by this route and `retractAdsOutcomes` and by NO other
    route); audit action `ads.outcomes_received`. Up to 500 per request (send pages for a back-fill; no
    limit on pages). Idempotent per `(kind, external_ref)`: the same order twice is stored once, and a
    later copy that carries a click id the first lacked fills it in. `external_ref` is the order / trial
    id in YOUR system and is the transaction id every upload carries, so the network never counts one
    outcome twice. A plain `email` is SHA-256-hashed at the door and dropped. `201` when any was new.
    `free_listing` is a free sign-up that is not a sale: omit `value_minor` (or send `0` with
    `currency`) and map it to its own, usually secondary, upload action. `renewal` is a plugin
    subscription / licence renewed (za-96): it goes to its own secondary action (the plugin feed,
    `getAdsPluginFeed`), never counted as a new sale. `consent` is stored per conversion and passed to
    the network exactly as sent; withdraw an outcome with `retractAdsOutcomes`. A long-lived API key
    (`zdk_…`) holding `ads.outcomes.write` (or `ads.manage`) in the connection's organisation
    authenticates here. Anything new starts the upload within minutes (the daily run is the safety net).

    Args:
        connection_id (UUID):
        body (SendAdsOutcomesBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsOutcomesIngested | Error]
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
    body: SendAdsOutcomesBody,
) -> AdsOutcomesIngested | Error | None:
    """The events API — send real outcomes (sales, trials, leads, sign-ups).

     Gated on `ads.manage` or `ads.outcomes.write` (KEYSCOPE — the narrow site-server key: exact-org,
    never inherited by a sub-account, accepted by this route and `retractAdsOutcomes` and by NO other
    route); audit action `ads.outcomes_received`. Up to 500 per request (send pages for a back-fill; no
    limit on pages). Idempotent per `(kind, external_ref)`: the same order twice is stored once, and a
    later copy that carries a click id the first lacked fills it in. `external_ref` is the order / trial
    id in YOUR system and is the transaction id every upload carries, so the network never counts one
    outcome twice. A plain `email` is SHA-256-hashed at the door and dropped. `201` when any was new.
    `free_listing` is a free sign-up that is not a sale: omit `value_minor` (or send `0` with
    `currency`) and map it to its own, usually secondary, upload action. `renewal` is a plugin
    subscription / licence renewed (za-96): it goes to its own secondary action (the plugin feed,
    `getAdsPluginFeed`), never counted as a new sale. `consent` is stored per conversion and passed to
    the network exactly as sent; withdraw an outcome with `retractAdsOutcomes`. A long-lived API key
    (`zdk_…`) holding `ads.outcomes.write` (or `ads.manage`) in the connection's organisation
    authenticates here. Anything new starts the upload within minutes (the daily run is the safety net).

    Args:
        connection_id (UUID):
        body (SendAdsOutcomesBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsOutcomesIngested | Error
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
    body: SendAdsOutcomesBody,
) -> Response[AdsOutcomesIngested | Error]:
    """The events API — send real outcomes (sales, trials, leads, sign-ups).

     Gated on `ads.manage` or `ads.outcomes.write` (KEYSCOPE — the narrow site-server key: exact-org,
    never inherited by a sub-account, accepted by this route and `retractAdsOutcomes` and by NO other
    route); audit action `ads.outcomes_received`. Up to 500 per request (send pages for a back-fill; no
    limit on pages). Idempotent per `(kind, external_ref)`: the same order twice is stored once, and a
    later copy that carries a click id the first lacked fills it in. `external_ref` is the order / trial
    id in YOUR system and is the transaction id every upload carries, so the network never counts one
    outcome twice. A plain `email` is SHA-256-hashed at the door and dropped. `201` when any was new.
    `free_listing` is a free sign-up that is not a sale: omit `value_minor` (or send `0` with
    `currency`) and map it to its own, usually secondary, upload action. `renewal` is a plugin
    subscription / licence renewed (za-96): it goes to its own secondary action (the plugin feed,
    `getAdsPluginFeed`), never counted as a new sale. `consent` is stored per conversion and passed to
    the network exactly as sent; withdraw an outcome with `retractAdsOutcomes`. A long-lived API key
    (`zdk_…`) holding `ads.outcomes.write` (or `ads.manage`) in the connection's organisation
    authenticates here. Anything new starts the upload within minutes (the daily run is the safety net).

    Args:
        connection_id (UUID):
        body (SendAdsOutcomesBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsOutcomesIngested | Error]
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
    body: SendAdsOutcomesBody,
) -> AdsOutcomesIngested | Error | None:
    """The events API — send real outcomes (sales, trials, leads, sign-ups).

     Gated on `ads.manage` or `ads.outcomes.write` (KEYSCOPE — the narrow site-server key: exact-org,
    never inherited by a sub-account, accepted by this route and `retractAdsOutcomes` and by NO other
    route); audit action `ads.outcomes_received`. Up to 500 per request (send pages for a back-fill; no
    limit on pages). Idempotent per `(kind, external_ref)`: the same order twice is stored once, and a
    later copy that carries a click id the first lacked fills it in. `external_ref` is the order / trial
    id in YOUR system and is the transaction id every upload carries, so the network never counts one
    outcome twice. A plain `email` is SHA-256-hashed at the door and dropped. `201` when any was new.
    `free_listing` is a free sign-up that is not a sale: omit `value_minor` (or send `0` with
    `currency`) and map it to its own, usually secondary, upload action. `renewal` is a plugin
    subscription / licence renewed (za-96): it goes to its own secondary action (the plugin feed,
    `getAdsPluginFeed`), never counted as a new sale. `consent` is stored per conversion and passed to
    the network exactly as sent; withdraw an outcome with `retractAdsOutcomes`. A long-lived API key
    (`zdk_…`) holding `ads.outcomes.write` (or `ads.manage`) in the connection's organisation
    authenticates here. Anything new starts the upload within minutes (the daily run is the safety net).

    Args:
        connection_id (UUID):
        body (SendAdsOutcomesBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsOutcomesIngested | Error
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
            body=body,
        )
    ).parsed
