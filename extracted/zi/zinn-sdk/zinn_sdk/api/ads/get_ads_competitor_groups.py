from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_competitor_groups_envelope import AdsCompetitorGroupsEnvelope
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/connections/{connection_id}/competitor-groups".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdsCompetitorGroupsEnvelope | Error | None:
    if response.status_code == 200:
        response_200 = AdsCompetitorGroupsEnvelope.from_dict(response.json())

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
) -> Response[AdsCompetitorGroupsEnvelope | Error]:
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
) -> Response[AdsCompetitorGroupsEnvelope | Error]:
    """Competitor ad groups in every language - thresholds and the last run (za-15, za-71).

     za-71 (docs/1006 §89): a rival the house table says must not be built (a free host, or a local brand
    searched off its market) is BLOCKED with EXACT campaign negatives instead, each verdict behind its
    own customer switch (`block_free_hosts`, `block_off_market`, Recommended on); in the customer's
    Automatic mode builds and blocks are sent through the change gate (kill switch, good standing) with
    an Undo, otherwise queued for approval. Gated on `ads.view`. On the caller's own connection. The
    daily audit (Temporal) reads the account's own search terms and proposes, for approval, one ad group
    `<Rival> alternative` per rival per language market whose searches reach the thresholds, with PHRASE
    keywords and one responsive search ad copied from an approved ad in that campaign (or the English ad
    translated in one batched call), with no competitor name in the ad text (docs/1006 §81). Proposals
    are ordinary approve-first changes (`listAdsChanges`). `enabled` is the competitor switch AND a plan
    carrying `ads_competitor_groups`. Read from stored rows, never a network call in the request.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsCompetitorGroupsEnvelope | Error]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> AdsCompetitorGroupsEnvelope | Error | None:
    """Competitor ad groups in every language - thresholds and the last run (za-15, za-71).

     za-71 (docs/1006 §89): a rival the house table says must not be built (a free host, or a local brand
    searched off its market) is BLOCKED with EXACT campaign negatives instead, each verdict behind its
    own customer switch (`block_free_hosts`, `block_off_market`, Recommended on); in the customer's
    Automatic mode builds and blocks are sent through the change gate (kill switch, good standing) with
    an Undo, otherwise queued for approval. Gated on `ads.view`. On the caller's own connection. The
    daily audit (Temporal) reads the account's own search terms and proposes, for approval, one ad group
    `<Rival> alternative` per rival per language market whose searches reach the thresholds, with PHRASE
    keywords and one responsive search ad copied from an approved ad in that campaign (or the English ad
    translated in one batched call), with no competitor name in the ad text (docs/1006 §81). Proposals
    are ordinary approve-first changes (`listAdsChanges`). `enabled` is the competitor switch AND a plan
    carrying `ads_competitor_groups`. Read from stored rows, never a network call in the request.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsCompetitorGroupsEnvelope | Error
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdsCompetitorGroupsEnvelope | Error]:
    """Competitor ad groups in every language - thresholds and the last run (za-15, za-71).

     za-71 (docs/1006 §89): a rival the house table says must not be built (a free host, or a local brand
    searched off its market) is BLOCKED with EXACT campaign negatives instead, each verdict behind its
    own customer switch (`block_free_hosts`, `block_off_market`, Recommended on); in the customer's
    Automatic mode builds and blocks are sent through the change gate (kill switch, good standing) with
    an Undo, otherwise queued for approval. Gated on `ads.view`. On the caller's own connection. The
    daily audit (Temporal) reads the account's own search terms and proposes, for approval, one ad group
    `<Rival> alternative` per rival per language market whose searches reach the thresholds, with PHRASE
    keywords and one responsive search ad copied from an approved ad in that campaign (or the English ad
    translated in one batched call), with no competitor name in the ad text (docs/1006 §81). Proposals
    are ordinary approve-first changes (`listAdsChanges`). `enabled` is the competitor switch AND a plan
    carrying `ads_competitor_groups`. Read from stored rows, never a network call in the request.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsCompetitorGroupsEnvelope | Error]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> AdsCompetitorGroupsEnvelope | Error | None:
    """Competitor ad groups in every language - thresholds and the last run (za-15, za-71).

     za-71 (docs/1006 §89): a rival the house table says must not be built (a free host, or a local brand
    searched off its market) is BLOCKED with EXACT campaign negatives instead, each verdict behind its
    own customer switch (`block_free_hosts`, `block_off_market`, Recommended on); in the customer's
    Automatic mode builds and blocks are sent through the change gate (kill switch, good standing) with
    an Undo, otherwise queued for approval. Gated on `ads.view`. On the caller's own connection. The
    daily audit (Temporal) reads the account's own search terms and proposes, for approval, one ad group
    `<Rival> alternative` per rival per language market whose searches reach the thresholds, with PHRASE
    keywords and one responsive search ad copied from an approved ad in that campaign (or the English ad
    translated in one batched call), with no competitor name in the ad text (docs/1006 §81). Proposals
    are ordinary approve-first changes (`listAdsChanges`). `enabled` is the competitor switch AND a plan
    carrying `ads_competitor_groups`. Read from stored rows, never a network call in the request.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsCompetitorGroupsEnvelope | Error
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
        )
    ).parsed
