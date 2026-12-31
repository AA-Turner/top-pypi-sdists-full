from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.marketplace_message_report_create import MarketplaceMessageReportCreate
from ...models.marketplace_message_report_receipt import MarketplaceMessageReportReceipt
from ...types import UNSET, Response, Unset


def _get_kwargs(
    conversation_id: UUID,
    *,
    body: MarketplaceMessageReportCreate,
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
        "method": "post",
        "url": "/v1/marketplace/conversations/{conversation_id}/report".format(
            conversation_id=quote(str(conversation_id), safe=""),
        ),
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MarketplaceMessageReportReceipt | None:
    if response.status_code == 200:
        response_200 = MarketplaceMessageReportReceipt.from_dict(response.json())

        return response_200

    if response.status_code == 201:
        response_201 = MarketplaceMessageReportReceipt.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | MarketplaceMessageReportReceipt]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    conversation_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MarketplaceMessageReportCreate,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | MarketplaceMessageReportReceipt]:
    """Report a message, or the person, to our staff.

     Only our staff read a report; the other side is never told. Name a `message_id` to report one
    message, leave it out to report the person. Reporting the same thing again while the first report is
    open returns that report with 200. At most 20 new reports per organization in 24 hours.

    Args:
        conversation_id (UUID):
        org_id (UUID | Unset):
        body (MarketplaceMessageReportCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceMessageReportReceipt]
    """

    kwargs = _get_kwargs(
        conversation_id=conversation_id,
        body=body,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    conversation_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MarketplaceMessageReportCreate,
    org_id: UUID | Unset = UNSET,
) -> Error | MarketplaceMessageReportReceipt | None:
    """Report a message, or the person, to our staff.

     Only our staff read a report; the other side is never told. Name a `message_id` to report one
    message, leave it out to report the person. Reporting the same thing again while the first report is
    open returns that report with 200. At most 20 new reports per organization in 24 hours.

    Args:
        conversation_id (UUID):
        org_id (UUID | Unset):
        body (MarketplaceMessageReportCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceMessageReportReceipt
    """

    return sync_detailed(
        conversation_id=conversation_id,
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    conversation_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MarketplaceMessageReportCreate,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | MarketplaceMessageReportReceipt]:
    """Report a message, or the person, to our staff.

     Only our staff read a report; the other side is never told. Name a `message_id` to report one
    message, leave it out to report the person. Reporting the same thing again while the first report is
    open returns that report with 200. At most 20 new reports per organization in 24 hours.

    Args:
        conversation_id (UUID):
        org_id (UUID | Unset):
        body (MarketplaceMessageReportCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceMessageReportReceipt]
    """

    kwargs = _get_kwargs(
        conversation_id=conversation_id,
        body=body,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    conversation_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MarketplaceMessageReportCreate,
    org_id: UUID | Unset = UNSET,
) -> Error | MarketplaceMessageReportReceipt | None:
    """Report a message, or the person, to our staff.

     Only our staff read a report; the other side is never told. Name a `message_id` to report one
    message, leave it out to report the person. Reporting the same thing again while the first report is
    open returns that report with 200. At most 20 new reports per organization in 24 hours.

    Args:
        conversation_id (UUID):
        org_id (UUID | Unset):
        body (MarketplaceMessageReportCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceMessageReportReceipt
    """

    return (
        await asyncio_detailed(
            conversation_id=conversation_id,
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
