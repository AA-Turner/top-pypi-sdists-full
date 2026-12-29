from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.marketplace_message import MarketplaceMessage
from ...models.marketplace_message_create import MarketplaceMessageCreate
from ...types import UNSET, Response, Unset


def _get_kwargs(
    listing_id: UUID,
    *,
    body: MarketplaceMessageCreate,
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
        "url": "/v1/marketplace/listings/{listing_id}/enquiries".format(
            listing_id=quote(str(listing_id), safe=""),
        ),
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MarketplaceMessage | None:
    if response.status_code == 201:
        response_201 = MarketplaceMessage.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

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
) -> Response[Error | MarketplaceMessage]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    listing_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MarketplaceMessageCreate,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | MarketplaceMessage]:
    """Ask a seller a question before buying.

     **Attachments are refused here entirely**: an attachment bypasses text scanning, we have no OCR, and
    on the one surface where nobody has paid there are therefore no files. Saying so is honest; scanning
    an image we cannot read would not be. New business here has moved to Zinn Hub®: `422` with detail
    code `MOVED_TO_ZINNHUB`, whose `message` is https://zinnhub.com/zinns/ (or `CLOSED`, with no
    address, for a branded reseller's client).

    Args:
        listing_id (UUID):
        org_id (UUID | Unset):
        body (MarketplaceMessageCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceMessage]
    """

    kwargs = _get_kwargs(
        listing_id=listing_id,
        body=body,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    listing_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MarketplaceMessageCreate,
    org_id: UUID | Unset = UNSET,
) -> Error | MarketplaceMessage | None:
    """Ask a seller a question before buying.

     **Attachments are refused here entirely**: an attachment bypasses text scanning, we have no OCR, and
    on the one surface where nobody has paid there are therefore no files. Saying so is honest; scanning
    an image we cannot read would not be. New business here has moved to Zinn Hub®: `422` with detail
    code `MOVED_TO_ZINNHUB`, whose `message` is https://zinnhub.com/zinns/ (or `CLOSED`, with no
    address, for a branded reseller's client).

    Args:
        listing_id (UUID):
        org_id (UUID | Unset):
        body (MarketplaceMessageCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceMessage
    """

    return sync_detailed(
        listing_id=listing_id,
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    listing_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MarketplaceMessageCreate,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | MarketplaceMessage]:
    """Ask a seller a question before buying.

     **Attachments are refused here entirely**: an attachment bypasses text scanning, we have no OCR, and
    on the one surface where nobody has paid there are therefore no files. Saying so is honest; scanning
    an image we cannot read would not be. New business here has moved to Zinn Hub®: `422` with detail
    code `MOVED_TO_ZINNHUB`, whose `message` is https://zinnhub.com/zinns/ (or `CLOSED`, with no
    address, for a branded reseller's client).

    Args:
        listing_id (UUID):
        org_id (UUID | Unset):
        body (MarketplaceMessageCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceMessage]
    """

    kwargs = _get_kwargs(
        listing_id=listing_id,
        body=body,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    listing_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MarketplaceMessageCreate,
    org_id: UUID | Unset = UNSET,
) -> Error | MarketplaceMessage | None:
    """Ask a seller a question before buying.

     **Attachments are refused here entirely**: an attachment bypasses text scanning, we have no OCR, and
    on the one surface where nobody has paid there are therefore no files. Saying so is honest; scanning
    an image we cannot read would not be. New business here has moved to Zinn Hub®: `422` with detail
    code `MOVED_TO_ZINNHUB`, whose `message` is https://zinnhub.com/zinns/ (or `CLOSED`, with no
    address, for a branded reseller's client).

    Args:
        listing_id (UUID):
        org_id (UUID | Unset):
        body (MarketplaceMessageCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceMessage
    """

    return (
        await asyncio_detailed(
            listing_id=listing_id,
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
