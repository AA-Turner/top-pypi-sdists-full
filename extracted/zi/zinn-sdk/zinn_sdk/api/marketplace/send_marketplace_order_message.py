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
from ...types import Response


def _get_kwargs(
    sale_id: UUID,
    *,
    body: MarketplaceMessageCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/marketplace/orders/{sale_id}/messages".format(
            sale_id=quote(str(sale_id), safe=""),
        ),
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
    sale_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MarketplaceMessageCreate,
) -> Response[Error | MarketplaceMessage]:
    """Send a message on an order.

     docs/133 D26. The on-platform contact policy applies and is **proportionate**: a message may be sent
    as written, sent and flagged quietly, sent with contact details masked, or held for review. There is
    no rung that refuses to send — a hard block is what generates the false positives honest sellers
    leave over, and they do not complain first.

    After an order exists, exchanging details is often the work itself — a guest post needs the target
    URL and the anchor, an asset transfer needs the registrar and the DNS — so the policy leans far less
    here than on a pre-sales enquiry, and least of all on an asset transfer.

    `held` is reported to the sender. It is the one case where "sent" would be a lie.

    Args:
        sale_id (UUID):
        body (MarketplaceMessageCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceMessage]
    """

    kwargs = _get_kwargs(
        sale_id=sale_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    sale_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MarketplaceMessageCreate,
) -> Error | MarketplaceMessage | None:
    """Send a message on an order.

     docs/133 D26. The on-platform contact policy applies and is **proportionate**: a message may be sent
    as written, sent and flagged quietly, sent with contact details masked, or held for review. There is
    no rung that refuses to send — a hard block is what generates the false positives honest sellers
    leave over, and they do not complain first.

    After an order exists, exchanging details is often the work itself — a guest post needs the target
    URL and the anchor, an asset transfer needs the registrar and the DNS — so the policy leans far less
    here than on a pre-sales enquiry, and least of all on an asset transfer.

    `held` is reported to the sender. It is the one case where "sent" would be a lie.

    Args:
        sale_id (UUID):
        body (MarketplaceMessageCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceMessage
    """

    return sync_detailed(
        sale_id=sale_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    sale_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MarketplaceMessageCreate,
) -> Response[Error | MarketplaceMessage]:
    """Send a message on an order.

     docs/133 D26. The on-platform contact policy applies and is **proportionate**: a message may be sent
    as written, sent and flagged quietly, sent with contact details masked, or held for review. There is
    no rung that refuses to send — a hard block is what generates the false positives honest sellers
    leave over, and they do not complain first.

    After an order exists, exchanging details is often the work itself — a guest post needs the target
    URL and the anchor, an asset transfer needs the registrar and the DNS — so the policy leans far less
    here than on a pre-sales enquiry, and least of all on an asset transfer.

    `held` is reported to the sender. It is the one case where "sent" would be a lie.

    Args:
        sale_id (UUID):
        body (MarketplaceMessageCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceMessage]
    """

    kwargs = _get_kwargs(
        sale_id=sale_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    sale_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MarketplaceMessageCreate,
) -> Error | MarketplaceMessage | None:
    """Send a message on an order.

     docs/133 D26. The on-platform contact policy applies and is **proportionate**: a message may be sent
    as written, sent and flagged quietly, sent with contact details masked, or held for review. There is
    no rung that refuses to send — a hard block is what generates the false positives honest sellers
    leave over, and they do not complain first.

    After an order exists, exchanging details is often the work itself — a guest post needs the target
    URL and the anchor, an asset transfer needs the registrar and the DNS — so the policy leans far less
    here than on a pre-sales enquiry, and least of all on an asset transfer.

    `held` is reported to the sender. It is the one case where "sent" would be a lie.

    Args:
        sale_id (UUID):
        body (MarketplaceMessageCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceMessage
    """

    return (
        await asyncio_detailed(
            sale_id=sale_id,
            client=client,
            body=body,
        )
    ).parsed
