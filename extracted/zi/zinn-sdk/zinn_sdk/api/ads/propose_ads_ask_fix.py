from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_change import AdsChange
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    ask_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/asks/{ask_id}/fix".format(
            ask_id=quote(str(ask_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AdsChange | Error | None:
    if response.status_code == 201:
        response_201 = AdsChange.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[AdsChange | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    ask_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdsChange | Error]:
    """Keep the answer's one fix as a change waiting for approval (za-N7).

     Gated on `ads.manage` in the ask's organisation and written to its activity log. Keeps the fix as
    ONE pending change in the approval queue (`proposed_by` the person, `summary` `auto_action`
    `ask_pause_campaign` or `ask_pause_keyword`). Nothing reaches the ad network until a person approves
    it (`POST /v1/ads/changes/{change_id}/approve`), where the kill switches, ceilings and standing
    still decide; an applied pause keeps its 30-day Undo. Asking twice returns the same change. `422
    askNoFix` when the answer offered none.

    Args:
        ask_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsChange | Error]
    """

    kwargs = _get_kwargs(
        ask_id=ask_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    ask_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> AdsChange | Error | None:
    """Keep the answer's one fix as a change waiting for approval (za-N7).

     Gated on `ads.manage` in the ask's organisation and written to its activity log. Keeps the fix as
    ONE pending change in the approval queue (`proposed_by` the person, `summary` `auto_action`
    `ask_pause_campaign` or `ask_pause_keyword`). Nothing reaches the ad network until a person approves
    it (`POST /v1/ads/changes/{change_id}/approve`), where the kill switches, ceilings and standing
    still decide; an applied pause keeps its 30-day Undo. Asking twice returns the same change. `422
    askNoFix` when the answer offered none.

    Args:
        ask_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsChange | Error
    """

    return sync_detailed(
        ask_id=ask_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    ask_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdsChange | Error]:
    """Keep the answer's one fix as a change waiting for approval (za-N7).

     Gated on `ads.manage` in the ask's organisation and written to its activity log. Keeps the fix as
    ONE pending change in the approval queue (`proposed_by` the person, `summary` `auto_action`
    `ask_pause_campaign` or `ask_pause_keyword`). Nothing reaches the ad network until a person approves
    it (`POST /v1/ads/changes/{change_id}/approve`), where the kill switches, ceilings and standing
    still decide; an applied pause keeps its 30-day Undo. Asking twice returns the same change. `422
    askNoFix` when the answer offered none.

    Args:
        ask_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsChange | Error]
    """

    kwargs = _get_kwargs(
        ask_id=ask_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    ask_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> AdsChange | Error | None:
    """Keep the answer's one fix as a change waiting for approval (za-N7).

     Gated on `ads.manage` in the ask's organisation and written to its activity log. Keeps the fix as
    ONE pending change in the approval queue (`proposed_by` the person, `summary` `auto_action`
    `ask_pause_campaign` or `ask_pause_keyword`). Nothing reaches the ad network until a person approves
    it (`POST /v1/ads/changes/{change_id}/approve`), where the kill switches, ceilings and standing
    still decide; an applied pause keeps its 30-day Undo. Asking twice returns the same change. `422
    askNoFix` when the answer offered none.

    Args:
        ask_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsChange | Error
    """

    return (
        await asyncio_detailed(
            ask_id=ask_id,
            client=client,
        )
    ).parsed
