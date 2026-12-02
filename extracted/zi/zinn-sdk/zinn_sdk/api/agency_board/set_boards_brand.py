from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.boards_brand import BoardsBrand
from ...models.boards_brand_write import BoardsBrandWrite
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: BoardsBrandWrite,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/boards/brand",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> BoardsBrand | Error | None:
    if response.status_code == 200:
        response_200 = BoardsBrand.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[BoardsBrand | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: BoardsBrandWrite,
    org_id: UUID | Unset = UNSET,
) -> Response[BoardsBrand | Error]:
    """Set the branding your shared boards carry.

     Creates or updates the identity on your board share links. Requires `agency.board.manage` — reading
    it is a view permission; changing what everyone you have shared a board with sees is not.

    ⛔ **This endpoint is why Boards branding bought nothing until 2026-09-15.** The resolver, the
    entitlement and the shared-board payload were all built and correct, and the only surface that could
    create the brand row required `reseller.manage` — which a Boards customer has no reason to hold.

    ⛔ Deliberately narrower than `PUT /v1/reseller/brand`. `panel_hostname` and `sending_domain` are
    **refused here by name**, as they are there: both are agency capabilities a Boards plan does not
    include, and both cost real money to provision.

    Refused with 422 when branding is not on your plan — storing a brand the resolver would decline to
    serve is configuration that silently does nothing.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (BoardsBrandWrite): What a Boards customer may set. ⛔ `panel_hostname` and
            `sending_domain` are absent deliberately and are refused by name if sent — they are agency
            capabilities.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BoardsBrand | Error]
    """

    kwargs = _get_kwargs(
        body=body,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: BoardsBrandWrite,
    org_id: UUID | Unset = UNSET,
) -> BoardsBrand | Error | None:
    """Set the branding your shared boards carry.

     Creates or updates the identity on your board share links. Requires `agency.board.manage` — reading
    it is a view permission; changing what everyone you have shared a board with sees is not.

    ⛔ **This endpoint is why Boards branding bought nothing until 2026-09-15.** The resolver, the
    entitlement and the shared-board payload were all built and correct, and the only surface that could
    create the brand row required `reseller.manage` — which a Boards customer has no reason to hold.

    ⛔ Deliberately narrower than `PUT /v1/reseller/brand`. `panel_hostname` and `sending_domain` are
    **refused here by name**, as they are there: both are agency capabilities a Boards plan does not
    include, and both cost real money to provision.

    Refused with 422 when branding is not on your plan — storing a brand the resolver would decline to
    serve is configuration that silently does nothing.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (BoardsBrandWrite): What a Boards customer may set. ⛔ `panel_hostname` and
            `sending_domain` are absent deliberately and are refused by name if sent — they are agency
            capabilities.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BoardsBrand | Error
    """

    return sync_detailed(
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: BoardsBrandWrite,
    org_id: UUID | Unset = UNSET,
) -> Response[BoardsBrand | Error]:
    """Set the branding your shared boards carry.

     Creates or updates the identity on your board share links. Requires `agency.board.manage` — reading
    it is a view permission; changing what everyone you have shared a board with sees is not.

    ⛔ **This endpoint is why Boards branding bought nothing until 2026-09-15.** The resolver, the
    entitlement and the shared-board payload were all built and correct, and the only surface that could
    create the brand row required `reseller.manage` — which a Boards customer has no reason to hold.

    ⛔ Deliberately narrower than `PUT /v1/reseller/brand`. `panel_hostname` and `sending_domain` are
    **refused here by name**, as they are there: both are agency capabilities a Boards plan does not
    include, and both cost real money to provision.

    Refused with 422 when branding is not on your plan — storing a brand the resolver would decline to
    serve is configuration that silently does nothing.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (BoardsBrandWrite): What a Boards customer may set. ⛔ `panel_hostname` and
            `sending_domain` are absent deliberately and are refused by name if sent — they are agency
            capabilities.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BoardsBrand | Error]
    """

    kwargs = _get_kwargs(
        body=body,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: BoardsBrandWrite,
    org_id: UUID | Unset = UNSET,
) -> BoardsBrand | Error | None:
    """Set the branding your shared boards carry.

     Creates or updates the identity on your board share links. Requires `agency.board.manage` — reading
    it is a view permission; changing what everyone you have shared a board with sees is not.

    ⛔ **This endpoint is why Boards branding bought nothing until 2026-09-15.** The resolver, the
    entitlement and the shared-board payload were all built and correct, and the only surface that could
    create the brand row required `reseller.manage` — which a Boards customer has no reason to hold.

    ⛔ Deliberately narrower than `PUT /v1/reseller/brand`. `panel_hostname` and `sending_domain` are
    **refused here by name**, as they are there: both are agency capabilities a Boards plan does not
    include, and both cost real money to provision.

    Refused with 422 when branding is not on your plan — storing a brand the resolver would decline to
    serve is configuration that silently does nothing.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (BoardsBrandWrite): What a Boards customer may set. ⛔ `panel_hostname` and
            `sending_domain` are absent deliberately and are refused by name if sent — they are agency
            capabilities.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BoardsBrand | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
