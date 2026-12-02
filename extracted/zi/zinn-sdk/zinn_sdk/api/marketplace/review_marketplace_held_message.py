from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.review_marketplace_held_message_body import ReviewMarketplaceHeldMessageBody
from ...models.review_marketplace_held_message_response_200 import ReviewMarketplaceHeldMessageResponse200
from ...types import Response


def _get_kwargs(
    message_id: UUID,
    *,
    body: ReviewMarketplaceHeldMessageBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/marketplace/held-messages/{message_id}".format(
            message_id=quote(str(message_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ReviewMarketplaceHeldMessageResponse200 | None:
    if response.status_code == 200:
        response_200 = ReviewMarketplaceHeldMessageResponse200.from_dict(response.json())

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
) -> Response[Error | ReviewMarketplaceHeldMessageResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    message_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ReviewMarketplaceHeldMessageBody,
) -> Response[Error | ReviewMarketplaceHeldMessageResponse200]:
    """Release a held message, or uphold the hold.

     `release: true` means **we were wrong** — the message is delivered and the overturn is recorded and
    counted. That count is the only input to the false-positive rate #2446 makes a first-class metric,
    so a release that quietly delivered and moved on would leave the number permanently at zero and the
    policy unmeasurable.

    Args:
        message_id (UUID):
        body (ReviewMarketplaceHeldMessageBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ReviewMarketplaceHeldMessageResponse200]
    """

    kwargs = _get_kwargs(
        message_id=message_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    message_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ReviewMarketplaceHeldMessageBody,
) -> Error | ReviewMarketplaceHeldMessageResponse200 | None:
    """Release a held message, or uphold the hold.

     `release: true` means **we were wrong** — the message is delivered and the overturn is recorded and
    counted. That count is the only input to the false-positive rate #2446 makes a first-class metric,
    so a release that quietly delivered and moved on would leave the number permanently at zero and the
    policy unmeasurable.

    Args:
        message_id (UUID):
        body (ReviewMarketplaceHeldMessageBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ReviewMarketplaceHeldMessageResponse200
    """

    return sync_detailed(
        message_id=message_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    message_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ReviewMarketplaceHeldMessageBody,
) -> Response[Error | ReviewMarketplaceHeldMessageResponse200]:
    """Release a held message, or uphold the hold.

     `release: true` means **we were wrong** — the message is delivered and the overturn is recorded and
    counted. That count is the only input to the false-positive rate #2446 makes a first-class metric,
    so a release that quietly delivered and moved on would leave the number permanently at zero and the
    policy unmeasurable.

    Args:
        message_id (UUID):
        body (ReviewMarketplaceHeldMessageBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ReviewMarketplaceHeldMessageResponse200]
    """

    kwargs = _get_kwargs(
        message_id=message_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    message_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ReviewMarketplaceHeldMessageBody,
) -> Error | ReviewMarketplaceHeldMessageResponse200 | None:
    """Release a held message, or uphold the hold.

     `release: true` means **we were wrong** — the message is delivered and the overturn is recorded and
    counted. That count is the only input to the false-positive rate #2446 makes a first-class metric,
    so a release that quietly delivered and moved on would leave the number permanently at zero and the
    policy unmeasurable.

    Args:
        message_id (UUID):
        body (ReviewMarketplaceHeldMessageBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ReviewMarketplaceHeldMessageResponse200
    """

    return (
        await asyncio_detailed(
            message_id=message_id,
            client=client,
            body=body,
        )
    ).parsed
