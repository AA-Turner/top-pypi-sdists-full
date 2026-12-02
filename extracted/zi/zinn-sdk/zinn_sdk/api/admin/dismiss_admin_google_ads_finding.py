from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.dismiss_admin_google_ads_finding_response_200 import DismissAdminGoogleAdsFindingResponse200
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    finding_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/google-ads/performance/findings/{finding_id}/dismiss".format(
            finding_id=quote(str(finding_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> DismissAdminGoogleAdsFindingResponse200 | Error | None:
    if response.status_code == 200:
        response_200 = DismissAdminGoogleAdsFindingResponse200.from_dict(response.json())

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

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[DismissAdminGoogleAdsFindingResponse200 | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    finding_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[DismissAdminGoogleAdsFindingResponse200 | Error]:
    """Close an audit finding without acting on it (audited).

     A dismissed finding stays dismissed: the daily audit does not raise it again. A Google
    recommendation is dismissed at Google too: 422 `refusal.googleAds.houseGateRefused` when OUR house
    owner-manual gate refuses that (nothing is sent, the finding stays open; ZA332; only the platform
    owner's own click sends that one dismissal, HOUSE-OWNER-CLICK as on apply), 503
    `refusal.googleAds.googleRefused` when Google refuses it. Audit action
    `google_ads.finding_dismissed`. Requires `campaigns.manage`. FIX r4: a lost reply is 503
    `refusal.googleAds.outcomeUnknown` and the next click 409 as on apply.

    Args:
        finding_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DismissAdminGoogleAdsFindingResponse200 | Error]
    """

    kwargs = _get_kwargs(
        finding_id=finding_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    finding_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> DismissAdminGoogleAdsFindingResponse200 | Error | None:
    """Close an audit finding without acting on it (audited).

     A dismissed finding stays dismissed: the daily audit does not raise it again. A Google
    recommendation is dismissed at Google too: 422 `refusal.googleAds.houseGateRefused` when OUR house
    owner-manual gate refuses that (nothing is sent, the finding stays open; ZA332; only the platform
    owner's own click sends that one dismissal, HOUSE-OWNER-CLICK as on apply), 503
    `refusal.googleAds.googleRefused` when Google refuses it. Audit action
    `google_ads.finding_dismissed`. Requires `campaigns.manage`. FIX r4: a lost reply is 503
    `refusal.googleAds.outcomeUnknown` and the next click 409 as on apply.

    Args:
        finding_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DismissAdminGoogleAdsFindingResponse200 | Error
    """

    return sync_detailed(
        finding_id=finding_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    finding_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[DismissAdminGoogleAdsFindingResponse200 | Error]:
    """Close an audit finding without acting on it (audited).

     A dismissed finding stays dismissed: the daily audit does not raise it again. A Google
    recommendation is dismissed at Google too: 422 `refusal.googleAds.houseGateRefused` when OUR house
    owner-manual gate refuses that (nothing is sent, the finding stays open; ZA332; only the platform
    owner's own click sends that one dismissal, HOUSE-OWNER-CLICK as on apply), 503
    `refusal.googleAds.googleRefused` when Google refuses it. Audit action
    `google_ads.finding_dismissed`. Requires `campaigns.manage`. FIX r4: a lost reply is 503
    `refusal.googleAds.outcomeUnknown` and the next click 409 as on apply.

    Args:
        finding_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DismissAdminGoogleAdsFindingResponse200 | Error]
    """

    kwargs = _get_kwargs(
        finding_id=finding_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    finding_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> DismissAdminGoogleAdsFindingResponse200 | Error | None:
    """Close an audit finding without acting on it (audited).

     A dismissed finding stays dismissed: the daily audit does not raise it again. A Google
    recommendation is dismissed at Google too: 422 `refusal.googleAds.houseGateRefused` when OUR house
    owner-manual gate refuses that (nothing is sent, the finding stays open; ZA332; only the platform
    owner's own click sends that one dismissal, HOUSE-OWNER-CLICK as on apply), 503
    `refusal.googleAds.googleRefused` when Google refuses it. Audit action
    `google_ads.finding_dismissed`. Requires `campaigns.manage`. FIX r4: a lost reply is 503
    `refusal.googleAds.outcomeUnknown` and the next click 409 as on apply.

    Args:
        finding_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DismissAdminGoogleAdsFindingResponse200 | Error
    """

    return (
        await asyncio_detailed(
            finding_id=finding_id,
            client=client,
        )
    ).parsed
