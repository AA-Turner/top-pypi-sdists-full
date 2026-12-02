from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.marketplace_contact_decision import MarketplaceContactDecision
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
        "url": "/v1/marketplace/orders/{sale_id}/messages/preview".format(
            sale_id=quote(str(sale_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MarketplaceContactDecision | None:
    if response.status_code == 200:
        response_200 = MarketplaceContactDecision.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | MarketplaceContactDecision]:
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
) -> Response[Error | MarketplaceContactDecision]:
    """Assess a draft before it is sent — the inline nudge.

     docs/133 D26, the top rung of the ladder and the one that does most of the work: most circumvention
    is naive, and telling someone once, before they send, that the platform holds the money and the
    guarantee stops most of it.

    Writes nothing and counts nothing, so it is safe to call on blur. Storing a policy event for a draft
    somebody then edits would also poison the false-positive rate with messages that were never sent.

    `nudge` is a message KEY, not a sentence — it is rendered in every locale by the client.

    Args:
        sale_id (UUID):
        body (MarketplaceMessageCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceContactDecision]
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
) -> Error | MarketplaceContactDecision | None:
    """Assess a draft before it is sent — the inline nudge.

     docs/133 D26, the top rung of the ladder and the one that does most of the work: most circumvention
    is naive, and telling someone once, before they send, that the platform holds the money and the
    guarantee stops most of it.

    Writes nothing and counts nothing, so it is safe to call on blur. Storing a policy event for a draft
    somebody then edits would also poison the false-positive rate with messages that were never sent.

    `nudge` is a message KEY, not a sentence — it is rendered in every locale by the client.

    Args:
        sale_id (UUID):
        body (MarketplaceMessageCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceContactDecision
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
) -> Response[Error | MarketplaceContactDecision]:
    """Assess a draft before it is sent — the inline nudge.

     docs/133 D26, the top rung of the ladder and the one that does most of the work: most circumvention
    is naive, and telling someone once, before they send, that the platform holds the money and the
    guarantee stops most of it.

    Writes nothing and counts nothing, so it is safe to call on blur. Storing a policy event for a draft
    somebody then edits would also poison the false-positive rate with messages that were never sent.

    `nudge` is a message KEY, not a sentence — it is rendered in every locale by the client.

    Args:
        sale_id (UUID):
        body (MarketplaceMessageCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceContactDecision]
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
) -> Error | MarketplaceContactDecision | None:
    """Assess a draft before it is sent — the inline nudge.

     docs/133 D26, the top rung of the ladder and the one that does most of the work: most circumvention
    is naive, and telling someone once, before they send, that the platform holds the money and the
    guarantee stops most of it.

    Writes nothing and counts nothing, so it is safe to call on blur. Storing a policy event for a draft
    somebody then edits would also poison the false-positive rate with messages that were never sent.

    `nudge` is a message KEY, not a sentence — it is rendered in every locale by the client.

    Args:
        sale_id (UUID):
        body (MarketplaceMessageCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceContactDecision
    """

    return (
        await asyncio_detailed(
            sale_id=sale_id,
            client=client,
            body=body,
        )
    ).parsed
