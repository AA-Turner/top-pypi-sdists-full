from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.cdn_move_offer_accept import CdnMoveOfferAccept
from ...models.cdn_swap import CdnSwap
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    site_id: UUID,
    *,
    body: CdnMoveOfferAccept | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/cdn/move-offer".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> CdnSwap | Error | None:
    if response.status_code == 202:
        response_202 = CdnSwap.from_dict(response.json())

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[CdnSwap | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CdnMoveOfferAccept | Unset = UNSET,
) -> Response[CdnSwap | Error]:
    """Move it now — accept the offer and start the move onto your other account.

     The click. Opening the e-mailed link moves nothing; this call does, and only for a signed-in member
    with `hosting.cdn.manage`. `token` is the one from the e-mailed link (`?move_offer=`); the banner's
    own button sends none.

    The offer is single-use and expires after seven days. A `422` names why in `details[0].code`:
    `offer_closed` (used, expired or never made), `link_invalid` (a forged token, or one for another
    site), `target_suspended` (the account we offered is suspended too) or `move_refused` (the move
    itself would not start). `503` with `unavailable` when the move could not be started right now.
    Accepted and refused clicks are both audit-logged. Poll `getSiteCdnSwap` for the move.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CdnMoveOfferAccept | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CdnSwap | Error]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CdnMoveOfferAccept | Unset = UNSET,
) -> CdnSwap | Error | None:
    """Move it now — accept the offer and start the move onto your other account.

     The click. Opening the e-mailed link moves nothing; this call does, and only for a signed-in member
    with `hosting.cdn.manage`. `token` is the one from the e-mailed link (`?move_offer=`); the banner's
    own button sends none.

    The offer is single-use and expires after seven days. A `422` names why in `details[0].code`:
    `offer_closed` (used, expired or never made), `link_invalid` (a forged token, or one for another
    site), `target_suspended` (the account we offered is suspended too) or `move_refused` (the move
    itself would not start). `503` with `unavailable` when the move could not be started right now.
    Accepted and refused clicks are both audit-logged. Poll `getSiteCdnSwap` for the move.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CdnMoveOfferAccept | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CdnSwap | Error
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CdnMoveOfferAccept | Unset = UNSET,
) -> Response[CdnSwap | Error]:
    """Move it now — accept the offer and start the move onto your other account.

     The click. Opening the e-mailed link moves nothing; this call does, and only for a signed-in member
    with `hosting.cdn.manage`. `token` is the one from the e-mailed link (`?move_offer=`); the banner's
    own button sends none.

    The offer is single-use and expires after seven days. A `422` names why in `details[0].code`:
    `offer_closed` (used, expired or never made), `link_invalid` (a forged token, or one for another
    site), `target_suspended` (the account we offered is suspended too) or `move_refused` (the move
    itself would not start). `503` with `unavailable` when the move could not be started right now.
    Accepted and refused clicks are both audit-logged. Poll `getSiteCdnSwap` for the move.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CdnMoveOfferAccept | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CdnSwap | Error]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CdnMoveOfferAccept | Unset = UNSET,
) -> CdnSwap | Error | None:
    """Move it now — accept the offer and start the move onto your other account.

     The click. Opening the e-mailed link moves nothing; this call does, and only for a signed-in member
    with `hosting.cdn.manage`. `token` is the one from the e-mailed link (`?move_offer=`); the banner's
    own button sends none.

    The offer is single-use and expires after seven days. A `422` names why in `details[0].code`:
    `offer_closed` (used, expired or never made), `link_invalid` (a forged token, or one for another
    site), `target_suspended` (the account we offered is suspended too) or `move_refused` (the move
    itself would not start). `503` with `unavailable` when the move could not be started right now.
    Accepted and refused clicks are both audit-logged. Poll `getSiteCdnSwap` for the move.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CdnMoveOfferAccept | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CdnSwap | Error
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
