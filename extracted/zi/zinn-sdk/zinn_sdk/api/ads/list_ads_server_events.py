from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_server_event_list import AdsServerEventList
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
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
        "method": "get",
        "url": "/v1/ads/events",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdsServerEventList | Error | None:
    if response.status_code == 200:
        response_200 = AdsServerEventList.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AdsServerEventList | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[AdsServerEventList | Error]:
    """The server events you sent, newest first, with what each connected network did.

     Gated on `ads.view`. docs/1006.d/features/za-129-server-events.md, za-129. The newest 50 events sent
    to `sendAdsServerEvents`, each with one `deliveries` row per connected ad account: `pending`
    (waiting to upload), `uploaded`, `failed` (the network refused it; tried again later, `reason` says
    why), `skipped` (no click id or hashed e-mail for that network, consent `DENIED` for a network that
    cannot carry consent, no upload action for its kind, or older than the network's window), or
    `waiting` (not yet fanned out). `networks` lists the accounts an event goes to (Google Ads,
    Microsoft Advertising, Meta, X — never a disconnected one) and `waiting` counts events not yet
    fanned out. The org is the caller's only org, or `org_id`.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsServerEventList | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> AdsServerEventList | Error | None:
    """The server events you sent, newest first, with what each connected network did.

     Gated on `ads.view`. docs/1006.d/features/za-129-server-events.md, za-129. The newest 50 events sent
    to `sendAdsServerEvents`, each with one `deliveries` row per connected ad account: `pending`
    (waiting to upload), `uploaded`, `failed` (the network refused it; tried again later, `reason` says
    why), `skipped` (no click id or hashed e-mail for that network, consent `DENIED` for a network that
    cannot carry consent, no upload action for its kind, or older than the network's window), or
    `waiting` (not yet fanned out). `networks` lists the accounts an event goes to (Google Ads,
    Microsoft Advertising, Meta, X — never a disconnected one) and `waiting` counts events not yet
    fanned out. The org is the caller's only org, or `org_id`.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsServerEventList | Error
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[AdsServerEventList | Error]:
    """The server events you sent, newest first, with what each connected network did.

     Gated on `ads.view`. docs/1006.d/features/za-129-server-events.md, za-129. The newest 50 events sent
    to `sendAdsServerEvents`, each with one `deliveries` row per connected ad account: `pending`
    (waiting to upload), `uploaded`, `failed` (the network refused it; tried again later, `reason` says
    why), `skipped` (no click id or hashed e-mail for that network, consent `DENIED` for a network that
    cannot carry consent, no upload action for its kind, or older than the network's window), or
    `waiting` (not yet fanned out). `networks` lists the accounts an event goes to (Google Ads,
    Microsoft Advertising, Meta, X — never a disconnected one) and `waiting` counts events not yet
    fanned out. The org is the caller's only org, or `org_id`.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsServerEventList | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> AdsServerEventList | Error | None:
    """The server events you sent, newest first, with what each connected network did.

     Gated on `ads.view`. docs/1006.d/features/za-129-server-events.md, za-129. The newest 50 events sent
    to `sendAdsServerEvents`, each with one `deliveries` row per connected ad account: `pending`
    (waiting to upload), `uploaded`, `failed` (the network refused it; tried again later, `reason` says
    why), `skipped` (no click id or hashed e-mail for that network, consent `DENIED` for a network that
    cannot carry consent, no upload action for its kind, or older than the network's window), or
    `waiting` (not yet fanned out). `networks` lists the accounts an event goes to (Google Ads,
    Microsoft Advertising, Meta, X — never a disconnected one) and `waiting` counts events not yet
    fanned out. The org is the caller's only org, or `org_id`.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsServerEventList | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
        )
    ).parsed
