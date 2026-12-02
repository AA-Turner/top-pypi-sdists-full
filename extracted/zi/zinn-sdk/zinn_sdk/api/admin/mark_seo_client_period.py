from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.seo_client_detail import SeoClientDetail
from ...models.seo_client_period_input import SeoClientPeriodInput
from ...types import Response


def _get_kwargs(
    engagement_id: UUID,
    month_no: int,
    *,
    body: SeoClientPeriodInput,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/seo-clients/{engagement_id}/periods/{month_no}".format(
            engagement_id=quote(str(engagement_id), safe=""),
            month_no=quote(str(month_no), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SeoClientDetail | None:
    if response.status_code == 200:
        response_200 = SeoClientDetail.from_dict(response.json())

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
) -> Response[Error | SeoClientDetail]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    engagement_id: UUID,
    month_no: int,
    *,
    client: AuthenticatedClient | Client,
    body: SeoClientPeriodInput,
) -> Response[Error | SeoClientDetail]:
    """Mark one month paid or not paid, with what was received.

     **Staff only** (`seo.clients.manage`). Records a payment; moves no money. A direct-wallet receipt
    never reaches Xero or the OSS/VAT feeds. Strict input, refused with 422 otherwise: `paid` is a JSON
    boolean (never the string "false"), `amount_minor` a JSON integer above 0 (never truncated from
    12.7, never `true`, never a string) and `method` one of the payment-method choices. Audit-logged as
    `seo_client.period_marked`.

    Args:
        engagement_id (UUID):
        month_no (int):
        body (SeoClientPeriodInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoClientDetail]
    """

    kwargs = _get_kwargs(
        engagement_id=engagement_id,
        month_no=month_no,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    engagement_id: UUID,
    month_no: int,
    *,
    client: AuthenticatedClient | Client,
    body: SeoClientPeriodInput,
) -> Error | SeoClientDetail | None:
    """Mark one month paid or not paid, with what was received.

     **Staff only** (`seo.clients.manage`). Records a payment; moves no money. A direct-wallet receipt
    never reaches Xero or the OSS/VAT feeds. Strict input, refused with 422 otherwise: `paid` is a JSON
    boolean (never the string "false"), `amount_minor` a JSON integer above 0 (never truncated from
    12.7, never `true`, never a string) and `method` one of the payment-method choices. Audit-logged as
    `seo_client.period_marked`.

    Args:
        engagement_id (UUID):
        month_no (int):
        body (SeoClientPeriodInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoClientDetail
    """

    return sync_detailed(
        engagement_id=engagement_id,
        month_no=month_no,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    engagement_id: UUID,
    month_no: int,
    *,
    client: AuthenticatedClient | Client,
    body: SeoClientPeriodInput,
) -> Response[Error | SeoClientDetail]:
    """Mark one month paid or not paid, with what was received.

     **Staff only** (`seo.clients.manage`). Records a payment; moves no money. A direct-wallet receipt
    never reaches Xero or the OSS/VAT feeds. Strict input, refused with 422 otherwise: `paid` is a JSON
    boolean (never the string "false"), `amount_minor` a JSON integer above 0 (never truncated from
    12.7, never `true`, never a string) and `method` one of the payment-method choices. Audit-logged as
    `seo_client.period_marked`.

    Args:
        engagement_id (UUID):
        month_no (int):
        body (SeoClientPeriodInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoClientDetail]
    """

    kwargs = _get_kwargs(
        engagement_id=engagement_id,
        month_no=month_no,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    engagement_id: UUID,
    month_no: int,
    *,
    client: AuthenticatedClient | Client,
    body: SeoClientPeriodInput,
) -> Error | SeoClientDetail | None:
    """Mark one month paid or not paid, with what was received.

     **Staff only** (`seo.clients.manage`). Records a payment; moves no money. A direct-wallet receipt
    never reaches Xero or the OSS/VAT feeds. Strict input, refused with 422 otherwise: `paid` is a JSON
    boolean (never the string "false"), `amount_minor` a JSON integer above 0 (never truncated from
    12.7, never `true`, never a string) and `method` one of the payment-method choices. Audit-logged as
    `seo_client.period_marked`.

    Args:
        engagement_id (UUID):
        month_no (int):
        body (SeoClientPeriodInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoClientDetail
    """

    return (
        await asyncio_detailed(
            engagement_id=engagement_id,
            month_no=month_no,
            client=client,
            body=body,
        )
    ).parsed
