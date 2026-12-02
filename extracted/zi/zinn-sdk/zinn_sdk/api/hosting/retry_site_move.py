from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.partner_site_move import PartnerSiteMove
from ...models.partner_site_move_retry import PartnerSiteMoveRetry
from ...types import UNSET, Response, Unset


def _get_kwargs(
    move_id: UUID,
    *,
    body: PartnerSiteMoveRetry | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/site-moves/{move_id}/retry".format(
            move_id=quote(str(move_id), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PartnerSiteMove | None:
    if response.status_code == 202:
        response_202 = PartnerSiteMove.from_dict(response.json())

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
) -> Response[Error | PartnerSiteMove]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    move_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: PartnerSiteMoveRetry | Unset = UNSET,
) -> Response[Error | PartnerSiteMove]:
    """Try a failed move-in again from your own panel.

     The customer's own retry of a site being moved in from PBN hosting, with the same rule as the
    partner's (`retryable: true` only). Requires `sites.create` in the site's organisation.

    Args:
        move_id (UUID):
        body (PartnerSiteMoveRetry | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerSiteMove]
    """

    kwargs = _get_kwargs(
        move_id=move_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    move_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: PartnerSiteMoveRetry | Unset = UNSET,
) -> Error | PartnerSiteMove | None:
    """Try a failed move-in again from your own panel.

     The customer's own retry of a site being moved in from PBN hosting, with the same rule as the
    partner's (`retryable: true` only). Requires `sites.create` in the site's organisation.

    Args:
        move_id (UUID):
        body (PartnerSiteMoveRetry | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerSiteMove
    """

    return sync_detailed(
        move_id=move_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    move_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: PartnerSiteMoveRetry | Unset = UNSET,
) -> Response[Error | PartnerSiteMove]:
    """Try a failed move-in again from your own panel.

     The customer's own retry of a site being moved in from PBN hosting, with the same rule as the
    partner's (`retryable: true` only). Requires `sites.create` in the site's organisation.

    Args:
        move_id (UUID):
        body (PartnerSiteMoveRetry | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerSiteMove]
    """

    kwargs = _get_kwargs(
        move_id=move_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    move_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: PartnerSiteMoveRetry | Unset = UNSET,
) -> Error | PartnerSiteMove | None:
    """Try a failed move-in again from your own panel.

     The customer's own retry of a site being moved in from PBN hosting, with the same rule as the
    partner's (`retryable: true` only). Requires `sites.create` in the site's organisation.

    Args:
        move_id (UUID):
        body (PartnerSiteMoveRetry | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerSiteMove
    """

    return (
        await asyncio_detailed(
            move_id=move_id,
            client=client,
            body=body,
        )
    ).parsed
