from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_prospecting_preview_envelope import AdsProspectingPreviewEnvelope
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
    preview_id: str,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/connections/{connection_id}/prospecting/{preview_id}".format(
            connection_id=quote(str(connection_id), safe=""),
            preview_id=quote(str(preview_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdsProspectingPreviewEnvelope | Error | None:
    if response.status_code == 200:
        response_200 = AdsProspectingPreviewEnvelope.from_dict(response.json())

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
) -> Response[AdsProspectingPreviewEnvelope | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    connection_id: UUID,
    preview_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdsProspectingPreviewEnvelope | Error]:
    """One Prospecting preview - building, ready with the plan, failed or expired (za-158).

     Gated on `ads.view`. On the caller's own connection. `building` while the workflow runs, `ready`
    with the plan, `failed` with the refusal (`error.code`, as for `buildAdsProspecting`), `expired`
    once the run is no longer kept or finished more than a day ago (its account read is stale: build it
    again).

    Args:
        connection_id (UUID):
        preview_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsProspectingPreviewEnvelope | Error]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        preview_id=preview_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    preview_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> AdsProspectingPreviewEnvelope | Error | None:
    """One Prospecting preview - building, ready with the plan, failed or expired (za-158).

     Gated on `ads.view`. On the caller's own connection. `building` while the workflow runs, `ready`
    with the plan, `failed` with the refusal (`error.code`, as for `buildAdsProspecting`), `expired`
    once the run is no longer kept or finished more than a day ago (its account read is stale: build it
    again).

    Args:
        connection_id (UUID):
        preview_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsProspectingPreviewEnvelope | Error
    """

    return sync_detailed(
        connection_id=connection_id,
        preview_id=preview_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    preview_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdsProspectingPreviewEnvelope | Error]:
    """One Prospecting preview - building, ready with the plan, failed or expired (za-158).

     Gated on `ads.view`. On the caller's own connection. `building` while the workflow runs, `ready`
    with the plan, `failed` with the refusal (`error.code`, as for `buildAdsProspecting`), `expired`
    once the run is no longer kept or finished more than a day ago (its account read is stale: build it
    again).

    Args:
        connection_id (UUID):
        preview_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsProspectingPreviewEnvelope | Error]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        preview_id=preview_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    preview_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> AdsProspectingPreviewEnvelope | Error | None:
    """One Prospecting preview - building, ready with the plan, failed or expired (za-158).

     Gated on `ads.view`. On the caller's own connection. `building` while the workflow runs, `ready`
    with the plan, `failed` with the refusal (`error.code`, as for `buildAdsProspecting`), `expired`
    once the run is no longer kept or finished more than a day ago (its account read is stale: build it
    again).

    Args:
        connection_id (UUID):
        preview_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsProspectingPreviewEnvelope | Error
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            preview_id=preview_id,
            client=client,
        )
    ).parsed
