from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.preview_ads_rule_body import PreviewAdsRuleBody
from ...models.preview_ads_rule_response_200 import PreviewAdsRuleResponse200
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
    *,
    body: PreviewAdsRuleBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/connections/{connection_id}/rules/preview".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PreviewAdsRuleResponse200 | None:
    if response.status_code == 200:
        response_200 = PreviewAdsRuleResponse200.from_dict(response.json())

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
) -> Response[Error | PreviewAdsRuleResponse200]:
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
    body: PreviewAdsRuleBody,
) -> Response[Error | PreviewAdsRuleResponse200]:
    """What a rule WOULD have done on the account's last N days of real figures (za-196).

     Gated on `ads.view`; writes nothing anywhere. The rule (saved or not) is replayed day by day over
    the last `days` (1-90, default 30) of the figures the daily audit stored for the account: on each
    day the metric is read over the window ending that day, the condition tested, and the cooldown and a
    simulated pause honoured exactly as a scheduled run would. `firings` lists each day and campaign it
    would have acted on with the reading. Campaigns the owner locked, or learning after a bid-strategy
    switch, are listed in `held`. `stale: true` when the stored figures are older than two days (the
    preview then says so instead of claiming nothing would have happened).

    Args:
        connection_id (UUID):
        body (PreviewAdsRuleBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PreviewAdsRuleResponse200]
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
    body: PreviewAdsRuleBody,
) -> Error | PreviewAdsRuleResponse200 | None:
    """What a rule WOULD have done on the account's last N days of real figures (za-196).

     Gated on `ads.view`; writes nothing anywhere. The rule (saved or not) is replayed day by day over
    the last `days` (1-90, default 30) of the figures the daily audit stored for the account: on each
    day the metric is read over the window ending that day, the condition tested, and the cooldown and a
    simulated pause honoured exactly as a scheduled run would. `firings` lists each day and campaign it
    would have acted on with the reading. Campaigns the owner locked, or learning after a bid-strategy
    switch, are listed in `held`. `stale: true` when the stored figures are older than two days (the
    preview then says so instead of claiming nothing would have happened).

    Args:
        connection_id (UUID):
        body (PreviewAdsRuleBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PreviewAdsRuleResponse200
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
    body: PreviewAdsRuleBody,
) -> Response[Error | PreviewAdsRuleResponse200]:
    """What a rule WOULD have done on the account's last N days of real figures (za-196).

     Gated on `ads.view`; writes nothing anywhere. The rule (saved or not) is replayed day by day over
    the last `days` (1-90, default 30) of the figures the daily audit stored for the account: on each
    day the metric is read over the window ending that day, the condition tested, and the cooldown and a
    simulated pause honoured exactly as a scheduled run would. `firings` lists each day and campaign it
    would have acted on with the reading. Campaigns the owner locked, or learning after a bid-strategy
    switch, are listed in `held`. `stale: true` when the stored figures are older than two days (the
    preview then says so instead of claiming nothing would have happened).

    Args:
        connection_id (UUID):
        body (PreviewAdsRuleBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PreviewAdsRuleResponse200]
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
    body: PreviewAdsRuleBody,
) -> Error | PreviewAdsRuleResponse200 | None:
    """What a rule WOULD have done on the account's last N days of real figures (za-196).

     Gated on `ads.view`; writes nothing anywhere. The rule (saved or not) is replayed day by day over
    the last `days` (1-90, default 30) of the figures the daily audit stored for the account: on each
    day the metric is read over the window ending that day, the condition tested, and the cooldown and a
    simulated pause honoured exactly as a scheduled run would. `firings` lists each day and campaign it
    would have acted on with the reading. Campaigns the owner locked, or learning after a bid-strategy
    switch, are listed in `held`. `stale: true` when the stored figures are older than two days (the
    preview then says so instead of claiming nothing would have happened).

    Args:
        connection_id (UUID):
        body (PreviewAdsRuleBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PreviewAdsRuleResponse200
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
            body=body,
        )
    ).parsed
