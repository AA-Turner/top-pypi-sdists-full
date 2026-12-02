from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.partner_site_move import PartnerSiteMove
from ...types import Response


def _get_kwargs(
    external_id: str,
    move_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/partner/customers/{external_id}/site-moves/{move_id}/cancel".format(
            external_id=quote(str(external_id), safe=""),
            move_id=quote(str(move_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PartnerSiteMove | None:
    if response.status_code == 200:
        response_200 = PartnerSiteMove.from_dict(response.json())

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
) -> Response[Error | PartnerSiteMove]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    external_id: str,
    move_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | PartnerSiteMove]:
    """Abandon a move that has not gone live, and give the slot back.

     Stops the move and removes the site it built on our hosting at once — it never served the customer's
    domain, so there is nothing to keep — which frees the slot. A move that replaced an empty site
    leaves that site where it is. A `live` move cannot be cancelled (`422` `move_is_live`); a `failed`
    or `cancelled` one is returned unchanged, except that a failed move's half-built site is removed the
    same way. Requires `partner.domains`.

    Args:
        external_id (str):
        move_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerSiteMove]
    """

    kwargs = _get_kwargs(
        external_id=external_id,
        move_id=move_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    external_id: str,
    move_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | PartnerSiteMove | None:
    """Abandon a move that has not gone live, and give the slot back.

     Stops the move and removes the site it built on our hosting at once — it never served the customer's
    domain, so there is nothing to keep — which frees the slot. A move that replaced an empty site
    leaves that site where it is. A `live` move cannot be cancelled (`422` `move_is_live`); a `failed`
    or `cancelled` one is returned unchanged, except that a failed move's half-built site is removed the
    same way. Requires `partner.domains`.

    Args:
        external_id (str):
        move_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerSiteMove
    """

    return sync_detailed(
        external_id=external_id,
        move_id=move_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    external_id: str,
    move_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | PartnerSiteMove]:
    """Abandon a move that has not gone live, and give the slot back.

     Stops the move and removes the site it built on our hosting at once — it never served the customer's
    domain, so there is nothing to keep — which frees the slot. A move that replaced an empty site
    leaves that site where it is. A `live` move cannot be cancelled (`422` `move_is_live`); a `failed`
    or `cancelled` one is returned unchanged, except that a failed move's half-built site is removed the
    same way. Requires `partner.domains`.

    Args:
        external_id (str):
        move_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerSiteMove]
    """

    kwargs = _get_kwargs(
        external_id=external_id,
        move_id=move_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    external_id: str,
    move_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | PartnerSiteMove | None:
    """Abandon a move that has not gone live, and give the slot back.

     Stops the move and removes the site it built on our hosting at once — it never served the customer's
    domain, so there is nothing to keep — which frees the slot. A move that replaced an empty site
    leaves that site where it is. A `live` move cannot be cancelled (`422` `move_is_live`); a `failed`
    or `cancelled` one is returned unchanged, except that a failed move's half-built site is removed the
    same way. Requires `partner.domains`.

    Args:
        external_id (str):
        move_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerSiteMove
    """

    return (
        await asyncio_detailed(
            external_id=external_id,
            move_id=move_id,
            client=client,
        )
    ).parsed
