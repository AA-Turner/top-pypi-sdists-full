from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_change import AdsChange
from ...models.create_ads_linkedin_change_body import CreateAdsLinkedinChangeBody
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
    *,
    body: CreateAdsLinkedinChangeBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/connections/{connection_id}/linkedin/changes".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AdsChange | Error | None:
    if response.status_code == 202:
        response_202 = AdsChange.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[AdsChange | Error]:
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
    body: CreateAdsLinkedinChangeBody,
) -> Response[AdsChange | Error]:
    """Pause, resume, re-budget or re-bid one LinkedIn campaign — the click is the approval (LIFULL).

     Gated on `ads.manage`; audit action `ads.linkedin_change`. The request is built from the campaign as
    LinkedIn holds it now, proposed and approved in one step, then sent by the apply workflow through
    the same gate as every write (kill switches, good standing, the spend ceilings weighed against the
    serving campaigns' daily budgets), with a 30-day Undo that puts back exactly what LinkedIn held.
    `amount_micros` is the new daily budget (`budget`) or bid (`bid`) in micros of the campaign's
    currency. Refusals (`422`): `noSuchConnection`, `linkedinNeedsWriteScope` (the grant is read-only:
    reconnect), `noSuchAd` (no such campaign), `linkedinNotEditable` (no budget or bid of its own, a bad
    amount, nothing would change, or the request carries a `placements` key: placement changes are never
    sent, so such a request is refused whole), `killed`, `paused`, `disconnected`, `notInGoodStanding`,
    `needsReconnect` and `linkedinReadFailed` (reading the campaign from LinkedIn failed; nothing is
    kept or sent). LinkedIn's Advertising API Standard Tier (granted 2026-11-27) accepts changes on
    every ad account; one LinkedIn still refuses (the member lacks an editing role on that account)
    fails on the change itself with `linkedinWriteNotAllowed`.

    Args:
        connection_id (UUID):
        body (CreateAdsLinkedinChangeBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsChange | Error]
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
    body: CreateAdsLinkedinChangeBody,
) -> AdsChange | Error | None:
    """Pause, resume, re-budget or re-bid one LinkedIn campaign — the click is the approval (LIFULL).

     Gated on `ads.manage`; audit action `ads.linkedin_change`. The request is built from the campaign as
    LinkedIn holds it now, proposed and approved in one step, then sent by the apply workflow through
    the same gate as every write (kill switches, good standing, the spend ceilings weighed against the
    serving campaigns' daily budgets), with a 30-day Undo that puts back exactly what LinkedIn held.
    `amount_micros` is the new daily budget (`budget`) or bid (`bid`) in micros of the campaign's
    currency. Refusals (`422`): `noSuchConnection`, `linkedinNeedsWriteScope` (the grant is read-only:
    reconnect), `noSuchAd` (no such campaign), `linkedinNotEditable` (no budget or bid of its own, a bad
    amount, nothing would change, or the request carries a `placements` key: placement changes are never
    sent, so such a request is refused whole), `killed`, `paused`, `disconnected`, `notInGoodStanding`,
    `needsReconnect` and `linkedinReadFailed` (reading the campaign from LinkedIn failed; nothing is
    kept or sent). LinkedIn's Advertising API Standard Tier (granted 2026-11-27) accepts changes on
    every ad account; one LinkedIn still refuses (the member lacks an editing role on that account)
    fails on the change itself with `linkedinWriteNotAllowed`.

    Args:
        connection_id (UUID):
        body (CreateAdsLinkedinChangeBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsChange | Error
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
    body: CreateAdsLinkedinChangeBody,
) -> Response[AdsChange | Error]:
    """Pause, resume, re-budget or re-bid one LinkedIn campaign — the click is the approval (LIFULL).

     Gated on `ads.manage`; audit action `ads.linkedin_change`. The request is built from the campaign as
    LinkedIn holds it now, proposed and approved in one step, then sent by the apply workflow through
    the same gate as every write (kill switches, good standing, the spend ceilings weighed against the
    serving campaigns' daily budgets), with a 30-day Undo that puts back exactly what LinkedIn held.
    `amount_micros` is the new daily budget (`budget`) or bid (`bid`) in micros of the campaign's
    currency. Refusals (`422`): `noSuchConnection`, `linkedinNeedsWriteScope` (the grant is read-only:
    reconnect), `noSuchAd` (no such campaign), `linkedinNotEditable` (no budget or bid of its own, a bad
    amount, nothing would change, or the request carries a `placements` key: placement changes are never
    sent, so such a request is refused whole), `killed`, `paused`, `disconnected`, `notInGoodStanding`,
    `needsReconnect` and `linkedinReadFailed` (reading the campaign from LinkedIn failed; nothing is
    kept or sent). LinkedIn's Advertising API Standard Tier (granted 2026-11-27) accepts changes on
    every ad account; one LinkedIn still refuses (the member lacks an editing role on that account)
    fails on the change itself with `linkedinWriteNotAllowed`.

    Args:
        connection_id (UUID):
        body (CreateAdsLinkedinChangeBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsChange | Error]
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
    body: CreateAdsLinkedinChangeBody,
) -> AdsChange | Error | None:
    """Pause, resume, re-budget or re-bid one LinkedIn campaign — the click is the approval (LIFULL).

     Gated on `ads.manage`; audit action `ads.linkedin_change`. The request is built from the campaign as
    LinkedIn holds it now, proposed and approved in one step, then sent by the apply workflow through
    the same gate as every write (kill switches, good standing, the spend ceilings weighed against the
    serving campaigns' daily budgets), with a 30-day Undo that puts back exactly what LinkedIn held.
    `amount_micros` is the new daily budget (`budget`) or bid (`bid`) in micros of the campaign's
    currency. Refusals (`422`): `noSuchConnection`, `linkedinNeedsWriteScope` (the grant is read-only:
    reconnect), `noSuchAd` (no such campaign), `linkedinNotEditable` (no budget or bid of its own, a bad
    amount, nothing would change, or the request carries a `placements` key: placement changes are never
    sent, so such a request is refused whole), `killed`, `paused`, `disconnected`, `notInGoodStanding`,
    `needsReconnect` and `linkedinReadFailed` (reading the campaign from LinkedIn failed; nothing is
    kept or sent). LinkedIn's Advertising API Standard Tier (granted 2026-11-27) accepts changes on
    every ad account; one LinkedIn still refuses (the member lacks an editing role on that account)
    fails on the change itself with `linkedinWriteNotAllowed`.

    Args:
        connection_id (UUID):
        body (CreateAdsLinkedinChangeBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsChange | Error
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
            body=body,
        )
    ).parsed
