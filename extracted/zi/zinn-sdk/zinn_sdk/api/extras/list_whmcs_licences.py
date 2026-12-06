from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.whmcs_licence_page import WhmcsLicencePage
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params["cursor"] = cursor

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/whmcs-licences",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | WhmcsLicencePage | None:
    if response.status_code == 200:
        response_200 = WhmcsLicencePage.from_dict(response.json())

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
) -> Response[Error | WhmcsLicencePage]:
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
) -> Response[Error | WhmcsLicencePage]:
    """List the organization's WHMCS licences.

     Every WHMCS licence the org holds through us, newest first: one bought as an add-on (on its own,
    beside a hosting or cloud-server order, or added later) and one chosen when a WHMCS site was
    created. We are an authorised WHMCS reseller; a licence comes from the keys we already hold or is
    ordered from WHMCS once the purchase is paid. Cursor-paginated, RLS-scoped; requires `billing.view`.
    The key itself is read with `revealWhmcsLicenceKey`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | WhmcsLicencePage]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        cursor=cursor,
        limit=limit,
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
) -> Error | WhmcsLicencePage | None:
    """List the organization's WHMCS licences.

     Every WHMCS licence the org holds through us, newest first: one bought as an add-on (on its own,
    beside a hosting or cloud-server order, or added later) and one chosen when a WHMCS site was
    created. We are an authorised WHMCS reseller; a licence comes from the keys we already hold or is
    ordered from WHMCS once the purchase is paid. Cursor-paginated, RLS-scoped; requires `billing.view`.
    The key itself is read with `revealWhmcsLicenceKey`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | WhmcsLicencePage
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
        cursor=cursor,
        limit=limit,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[Error | WhmcsLicencePage]:
    """List the organization's WHMCS licences.

     Every WHMCS licence the org holds through us, newest first: one bought as an add-on (on its own,
    beside a hosting or cloud-server order, or added later) and one chosen when a WHMCS site was
    created. We are an authorised WHMCS reseller; a licence comes from the keys we already hold or is
    ordered from WHMCS once the purchase is paid. Cursor-paginated, RLS-scoped; requires `billing.view`.
    The key itself is read with `revealWhmcsLicenceKey`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | WhmcsLicencePage]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        cursor=cursor,
        limit=limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Error | WhmcsLicencePage | None:
    """List the organization's WHMCS licences.

     Every WHMCS licence the org holds through us, newest first: one bought as an add-on (on its own,
    beside a hosting or cloud-server order, or added later) and one chosen when a WHMCS site was
    created. We are an authorised WHMCS reseller; a licence comes from the keys we already hold or is
    ordered from WHMCS once the purchase is paid. Cursor-paginated, RLS-scoped; requires `billing.view`.
    The key itself is read with `revealWhmcsLicenceKey`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | WhmcsLicencePage
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
            cursor=cursor,
            limit=limit,
        )
    ).parsed
