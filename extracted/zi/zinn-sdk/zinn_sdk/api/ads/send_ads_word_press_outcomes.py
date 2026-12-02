from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_outcomes_ingested import AdsOutcomesIngested
from ...models.error import Error
from ...models.send_ads_word_press_outcomes_body import SendAdsWordPressOutcomesBody
from ...types import Response


def _get_kwargs(
    *,
    body: SendAdsWordPressOutcomesBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/public/ads-wordpress/outcomes",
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
    *,
    client: AuthenticatedClient,
    body: SendAdsWordPressOutcomesBody,
) -> Response[AdsOutcomesIngested | Error]:
    """The plugin sends the site's paid orders, free trials and sent forms to the outcome pipeline.

     Site token only. The same outcome shape and store as the events API (`POST
    /v1/ads/connections/{connection_id}/outcomes`), for every connection of the site's organisation that
    is not disconnected, then pushed to the networks within minutes. Only `purchase`, `trial` and `lead`
    (a 422 otherwise). A `lead` is a form sent, reported from the form plugin's own server hook with the
    reference the browser tag sends for it (`<ref_prefix>-lead-<form plugin>-<random id>`), so the
    network counts it once; it carries no value, no e-mail, no referrer and no page (dropped whatever
    the request says: nothing a visitor typed leaves the site), and at most 300 a site per hour are
    stored (the rest are counted in `rate_limited`). The reference is forced into the site's own
    namespace (`<ref_prefix>-<order number>`, the same transaction id the browser tag sends, so the
    network counts a sale once), the host is the connected site's whatever `outcome_url` says, and the
    source is `store`. Click ids and the e-mail are stored and forwarded only when an outcome's
    `consent` is `GRANTED` (the order page's own consent); otherwise they are dropped, whatever the
    request carries. Idempotent per order: a re-sent order stores nothing new. Audit action
    `ads.outcomes_received` when something was stored.

    Args:
        body (SendAdsWordPressOutcomesBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsOutcomesIngested | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient,
    body: SendAdsWordPressOutcomesBody,
) -> AdsOutcomesIngested | Error | None:
    """The plugin sends the site's paid orders, free trials and sent forms to the outcome pipeline.

     Site token only. The same outcome shape and store as the events API (`POST
    /v1/ads/connections/{connection_id}/outcomes`), for every connection of the site's organisation that
    is not disconnected, then pushed to the networks within minutes. Only `purchase`, `trial` and `lead`
    (a 422 otherwise). A `lead` is a form sent, reported from the form plugin's own server hook with the
    reference the browser tag sends for it (`<ref_prefix>-lead-<form plugin>-<random id>`), so the
    network counts it once; it carries no value, no e-mail, no referrer and no page (dropped whatever
    the request says: nothing a visitor typed leaves the site), and at most 300 a site per hour are
    stored (the rest are counted in `rate_limited`). The reference is forced into the site's own
    namespace (`<ref_prefix>-<order number>`, the same transaction id the browser tag sends, so the
    network counts a sale once), the host is the connected site's whatever `outcome_url` says, and the
    source is `store`. Click ids and the e-mail are stored and forwarded only when an outcome's
    `consent` is `GRANTED` (the order page's own consent); otherwise they are dropped, whatever the
    request carries. Idempotent per order: a re-sent order stores nothing new. Audit action
    `ads.outcomes_received` when something was stored.

    Args:
        body (SendAdsWordPressOutcomesBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsOutcomesIngested | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    body: SendAdsWordPressOutcomesBody,
) -> Response[AdsOutcomesIngested | Error]:
    """The plugin sends the site's paid orders, free trials and sent forms to the outcome pipeline.

     Site token only. The same outcome shape and store as the events API (`POST
    /v1/ads/connections/{connection_id}/outcomes`), for every connection of the site's organisation that
    is not disconnected, then pushed to the networks within minutes. Only `purchase`, `trial` and `lead`
    (a 422 otherwise). A `lead` is a form sent, reported from the form plugin's own server hook with the
    reference the browser tag sends for it (`<ref_prefix>-lead-<form plugin>-<random id>`), so the
    network counts it once; it carries no value, no e-mail, no referrer and no page (dropped whatever
    the request says: nothing a visitor typed leaves the site), and at most 300 a site per hour are
    stored (the rest are counted in `rate_limited`). The reference is forced into the site's own
    namespace (`<ref_prefix>-<order number>`, the same transaction id the browser tag sends, so the
    network counts a sale once), the host is the connected site's whatever `outcome_url` says, and the
    source is `store`. Click ids and the e-mail are stored and forwarded only when an outcome's
    `consent` is `GRANTED` (the order page's own consent); otherwise they are dropped, whatever the
    request carries. Idempotent per order: a re-sent order stores nothing new. Audit action
    `ads.outcomes_received` when something was stored.

    Args:
        body (SendAdsWordPressOutcomesBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsOutcomesIngested | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient,
    body: SendAdsWordPressOutcomesBody,
) -> AdsOutcomesIngested | Error | None:
    """The plugin sends the site's paid orders, free trials and sent forms to the outcome pipeline.

     Site token only. The same outcome shape and store as the events API (`POST
    /v1/ads/connections/{connection_id}/outcomes`), for every connection of the site's organisation that
    is not disconnected, then pushed to the networks within minutes. Only `purchase`, `trial` and `lead`
    (a 422 otherwise). A `lead` is a form sent, reported from the form plugin's own server hook with the
    reference the browser tag sends for it (`<ref_prefix>-lead-<form plugin>-<random id>`), so the
    network counts it once; it carries no value, no e-mail, no referrer and no page (dropped whatever
    the request says: nothing a visitor typed leaves the site), and at most 300 a site per hour are
    stored (the rest are counted in `rate_limited`). The reference is forced into the site's own
    namespace (`<ref_prefix>-<order number>`, the same transaction id the browser tag sends, so the
    network counts a sale once), the host is the connected site's whatever `outcome_url` says, and the
    source is `store`. Click ids and the e-mail are stored and forwarded only when an outcome's
    `consent` is `GRANTED` (the order page's own consent); otherwise they are dropped, whatever the
    request carries. Idempotent per order: a re-sent order stores nothing new. Audit action
    `ads.outcomes_received` when something was stored.

    Args:
        body (SendAdsWordPressOutcomesBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsOutcomesIngested | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
