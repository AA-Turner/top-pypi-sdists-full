from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.restore_ads_zaraz_version_response_200 import RestoreAdsZarazVersionResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    connection_id: UUID,
    version_id: UUID,
    *,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/zaraz/connections/{connection_id}/versions/{version_id}/restore".format(
            connection_id=quote(str(connection_id), safe=""),
            version_id=quote(str(version_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | RestoreAdsZarazVersionResponse200 | None:
    if response.status_code == 200:
        response_200 = RestoreAdsZarazVersionResponse200.from_dict(response.json())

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
) -> Response[Error | RestoreAdsZarazVersionResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    connection_id: UUID,
    version_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | RestoreAdsZarazVersionResponse200]:
    """Undo - write an earlier version of the zone's Zaraz configuration back (30 days).

     za-133 (docs/1006 §110). Gated on `ads.manage`; audit action `ads.zaraz_undo`. A version of another
    connection is 404; one older than 30 days is `undoExpired`; a zone holding secret variables not ours
    is `foreignSecrets`.

    Args:
        connection_id (UUID):
        version_id (UUID):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RestoreAdsZarazVersionResponse200]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        version_id=version_id,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    version_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Error | RestoreAdsZarazVersionResponse200 | None:
    """Undo - write an earlier version of the zone's Zaraz configuration back (30 days).

     za-133 (docs/1006 §110). Gated on `ads.manage`; audit action `ads.zaraz_undo`. A version of another
    connection is 404; one older than 30 days is `undoExpired`; a zone holding secret variables not ours
    is `foreignSecrets`.

    Args:
        connection_id (UUID):
        version_id (UUID):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RestoreAdsZarazVersionResponse200
    """

    return sync_detailed(
        connection_id=connection_id,
        version_id=version_id,
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    version_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | RestoreAdsZarazVersionResponse200]:
    """Undo - write an earlier version of the zone's Zaraz configuration back (30 days).

     za-133 (docs/1006 §110). Gated on `ads.manage`; audit action `ads.zaraz_undo`. A version of another
    connection is 404; one older than 30 days is `undoExpired`; a zone holding secret variables not ours
    is `foreignSecrets`.

    Args:
        connection_id (UUID):
        version_id (UUID):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RestoreAdsZarazVersionResponse200]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        version_id=version_id,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    version_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Error | RestoreAdsZarazVersionResponse200 | None:
    """Undo - write an earlier version of the zone's Zaraz configuration back (30 days).

     za-133 (docs/1006 §110). Gated on `ads.manage`; audit action `ads.zaraz_undo`. A version of another
    connection is 404; one older than 30 days is `undoExpired`; a zone holding secret variables not ours
    is `foreignSecrets`.

    Args:
        connection_id (UUID):
        version_id (UUID):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RestoreAdsZarazVersionResponse200
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            version_id=version_id,
            client=client,
            org_id=org_id,
        )
    ).parsed
