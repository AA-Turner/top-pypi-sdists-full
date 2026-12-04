from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.extra_purchase_page import ExtraPurchasePage
from ...models.extra_purchase_status import ExtraPurchaseStatus
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    status: ExtraPurchaseStatus | Unset = UNSET,
    locale: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params["cursor"] = cursor

    params["limit"] = limit

    json_status: str | Unset = UNSET
    if not isinstance(status, Unset):
        json_status = status.value

    params["status"] = json_status

    params["locale"] = locale

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/extra-purchases",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ExtraPurchasePage | None:
    if response.status_code == 200:
        response_200 = ExtraPurchasePage.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ExtraPurchasePage]:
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
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    status: ExtraPurchaseStatus | Unset = UNSET,
    locale: str | Unset = UNSET,
) -> Response[Error | ExtraPurchasePage]:
    """List the organization's extra purchases.

     The org's extra purchases + their fulfilment outcome, newest first. Cursor-paginated, RLS-scoped;
    requires `billing.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        status (ExtraPurchaseStatus | Unset): An extra purchase's lifecycle state.
            `awaiting_payment` (Q225): placed by a one-click buy with nothing on file to charge,
            waiting for the customer to pay its order on-session — never charged, never a failure, and
            not a product the customer holds until it moves to `fulfilling`. `superseded` (Q321): an
            SEO tool tier replaced by an upgrade of the same tool — paid for the periods it covered,
            its renewal stopped, and it no longer grants anything.
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ExtraPurchasePage]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        cursor=cursor,
        limit=limit,
        status=status,
        locale=locale,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    status: ExtraPurchaseStatus | Unset = UNSET,
    locale: str | Unset = UNSET,
) -> Error | ExtraPurchasePage | None:
    """List the organization's extra purchases.

     The org's extra purchases + their fulfilment outcome, newest first. Cursor-paginated, RLS-scoped;
    requires `billing.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        status (ExtraPurchaseStatus | Unset): An extra purchase's lifecycle state.
            `awaiting_payment` (Q225): placed by a one-click buy with nothing on file to charge,
            waiting for the customer to pay its order on-session — never charged, never a failure, and
            not a product the customer holds until it moves to `fulfilling`. `superseded` (Q321): an
            SEO tool tier replaced by an upgrade of the same tool — paid for the periods it covered,
            its renewal stopped, and it no longer grants anything.
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ExtraPurchasePage
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
        cursor=cursor,
        limit=limit,
        status=status,
        locale=locale,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    status: ExtraPurchaseStatus | Unset = UNSET,
    locale: str | Unset = UNSET,
) -> Response[Error | ExtraPurchasePage]:
    """List the organization's extra purchases.

     The org's extra purchases + their fulfilment outcome, newest first. Cursor-paginated, RLS-scoped;
    requires `billing.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        status (ExtraPurchaseStatus | Unset): An extra purchase's lifecycle state.
            `awaiting_payment` (Q225): placed by a one-click buy with nothing on file to charge,
            waiting for the customer to pay its order on-session — never charged, never a failure, and
            not a product the customer holds until it moves to `fulfilling`. `superseded` (Q321): an
            SEO tool tier replaced by an upgrade of the same tool — paid for the periods it covered,
            its renewal stopped, and it no longer grants anything.
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ExtraPurchasePage]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        cursor=cursor,
        limit=limit,
        status=status,
        locale=locale,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    status: ExtraPurchaseStatus | Unset = UNSET,
    locale: str | Unset = UNSET,
) -> Error | ExtraPurchasePage | None:
    """List the organization's extra purchases.

     The org's extra purchases + their fulfilment outcome, newest first. Cursor-paginated, RLS-scoped;
    requires `billing.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        status (ExtraPurchaseStatus | Unset): An extra purchase's lifecycle state.
            `awaiting_payment` (Q225): placed by a one-click buy with nothing on file to charge,
            waiting for the customer to pay its order on-session — never charged, never a failure, and
            not a product the customer holds until it moves to `fulfilling`. `superseded` (Q321): an
            SEO tool tier replaced by an upgrade of the same tool — paid for the periods it covered,
            its renewal stopped, and it no longer grants anything.
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ExtraPurchasePage
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
            cursor=cursor,
            limit=limit,
            status=status,
            locale=locale,
        )
    ).parsed
