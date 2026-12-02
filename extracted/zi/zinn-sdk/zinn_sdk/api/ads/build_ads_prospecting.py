from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_prospecting_preview_envelope import AdsProspectingPreviewEnvelope
from ...models.ads_prospecting_request import AdsProspectingRequest
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
    *,
    body: AdsProspectingRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/connections/{connection_id}/prospecting".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdsProspectingPreviewEnvelope | Error | None:
    if response.status_code == 202:
        response_202 = AdsProspectingPreviewEnvelope.from_dict(response.json())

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
) -> Response[AdsProspectingPreviewEnvelope | Error]:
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
    body: AdsProspectingRequest,
) -> Response[AdsProspectingPreviewEnvelope | Error]:
    """Start building a Prospecting campaign preview from intent groups (za-158).

     Gated on `ads.manage`. Validates the template and its gates from stored rows, then STARTS the
    preview workflow and answers 202 with its `preview_id`; the account read (collision replay), the ONE
    batched translation and the ONE batched AI-writer request run in that workflow, never in the
    request. Poll `getAdsProspectingPreview`. The same input the same day is the same preview (a running
    or built one is not started again). The preview is one new Search campaign: a `category` group, a
    `problem` group, one `<Rival> alternative` group per PAID competitor (a free host is skipped,
    `notPaidCompetitor`; all are skipped without the competitor switch and plan, `competitorsOff`) and a
    `brand` group, every keyword on EXACT and PHRASE. The business type's starter negatives, plus the
    free-seeker class when `paid` is true; every negative passes the collision replay over the account's
    keywords and searches and the template's own keywords, and one that would block any of them is
    `dropped` with its reasons. Each group's ad names its topic and must reach GOOD (`waiting`,
    `adBelowGood` otherwise); the whole request passes the ad-quality gate (`status: refused`,
    `refused`). Refusals: `prospectingInvalid` (with the field), `killed`, `notInGoodStanding`,
    `needsReconnect`, `prospectingUnavailable`.

    Args:
        connection_id (UUID):
        body (AdsProspectingRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsProspectingPreviewEnvelope | Error]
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
    body: AdsProspectingRequest,
) -> AdsProspectingPreviewEnvelope | Error | None:
    """Start building a Prospecting campaign preview from intent groups (za-158).

     Gated on `ads.manage`. Validates the template and its gates from stored rows, then STARTS the
    preview workflow and answers 202 with its `preview_id`; the account read (collision replay), the ONE
    batched translation and the ONE batched AI-writer request run in that workflow, never in the
    request. Poll `getAdsProspectingPreview`. The same input the same day is the same preview (a running
    or built one is not started again). The preview is one new Search campaign: a `category` group, a
    `problem` group, one `<Rival> alternative` group per PAID competitor (a free host is skipped,
    `notPaidCompetitor`; all are skipped without the competitor switch and plan, `competitorsOff`) and a
    `brand` group, every keyword on EXACT and PHRASE. The business type's starter negatives, plus the
    free-seeker class when `paid` is true; every negative passes the collision replay over the account's
    keywords and searches and the template's own keywords, and one that would block any of them is
    `dropped` with its reasons. Each group's ad names its topic and must reach GOOD (`waiting`,
    `adBelowGood` otherwise); the whole request passes the ad-quality gate (`status: refused`,
    `refused`). Refusals: `prospectingInvalid` (with the field), `killed`, `notInGoodStanding`,
    `needsReconnect`, `prospectingUnavailable`.

    Args:
        connection_id (UUID):
        body (AdsProspectingRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsProspectingPreviewEnvelope | Error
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
    body: AdsProspectingRequest,
) -> Response[AdsProspectingPreviewEnvelope | Error]:
    """Start building a Prospecting campaign preview from intent groups (za-158).

     Gated on `ads.manage`. Validates the template and its gates from stored rows, then STARTS the
    preview workflow and answers 202 with its `preview_id`; the account read (collision replay), the ONE
    batched translation and the ONE batched AI-writer request run in that workflow, never in the
    request. Poll `getAdsProspectingPreview`. The same input the same day is the same preview (a running
    or built one is not started again). The preview is one new Search campaign: a `category` group, a
    `problem` group, one `<Rival> alternative` group per PAID competitor (a free host is skipped,
    `notPaidCompetitor`; all are skipped without the competitor switch and plan, `competitorsOff`) and a
    `brand` group, every keyword on EXACT and PHRASE. The business type's starter negatives, plus the
    free-seeker class when `paid` is true; every negative passes the collision replay over the account's
    keywords and searches and the template's own keywords, and one that would block any of them is
    `dropped` with its reasons. Each group's ad names its topic and must reach GOOD (`waiting`,
    `adBelowGood` otherwise); the whole request passes the ad-quality gate (`status: refused`,
    `refused`). Refusals: `prospectingInvalid` (with the field), `killed`, `notInGoodStanding`,
    `needsReconnect`, `prospectingUnavailable`.

    Args:
        connection_id (UUID):
        body (AdsProspectingRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsProspectingPreviewEnvelope | Error]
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
    body: AdsProspectingRequest,
) -> AdsProspectingPreviewEnvelope | Error | None:
    """Start building a Prospecting campaign preview from intent groups (za-158).

     Gated on `ads.manage`. Validates the template and its gates from stored rows, then STARTS the
    preview workflow and answers 202 with its `preview_id`; the account read (collision replay), the ONE
    batched translation and the ONE batched AI-writer request run in that workflow, never in the
    request. Poll `getAdsProspectingPreview`. The same input the same day is the same preview (a running
    or built one is not started again). The preview is one new Search campaign: a `category` group, a
    `problem` group, one `<Rival> alternative` group per PAID competitor (a free host is skipped,
    `notPaidCompetitor`; all are skipped without the competitor switch and plan, `competitorsOff`) and a
    `brand` group, every keyword on EXACT and PHRASE. The business type's starter negatives, plus the
    free-seeker class when `paid` is true; every negative passes the collision replay over the account's
    keywords and searches and the template's own keywords, and one that would block any of them is
    `dropped` with its reasons. Each group's ad names its topic and must reach GOOD (`waiting`,
    `adBelowGood` otherwise); the whole request passes the ad-quality gate (`status: refused`,
    `refused`). Refusals: `prospectingInvalid` (with the field), `killed`, `notInGoodStanding`,
    `needsReconnect`, `prospectingUnavailable`.

    Args:
        connection_id (UUID):
        body (AdsProspectingRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsProspectingPreviewEnvelope | Error
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
            body=body,
        )
    ).parsed
