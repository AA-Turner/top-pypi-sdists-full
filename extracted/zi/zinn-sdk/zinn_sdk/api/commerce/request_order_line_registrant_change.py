from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.order_line_registrant_request import OrderLineRegistrantRequest
from ...models.order_line_registrant_requested import OrderLineRegistrantRequested
from ...types import Response


def _get_kwargs(
    order_id: UUID,
    line_id: UUID,
    *,
    body: OrderLineRegistrantRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/orders/{order_id}/lines/{line_id}/registrant".format(
            order_id=quote(str(order_id), safe=""),
            line_id=quote(str(line_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | OrderLineRegistrantRequested | None:
    if response.status_code == 202:
        response_202 = OrderLineRegistrantRequested.from_dict(response.json())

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

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | OrderLineRegistrantRequested]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    order_id: UUID,
    line_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: OrderLineRegistrantRequest,
) -> Response[Error | OrderLineRegistrantRequested]:
    """Ask for a new owner on your held domain transfer.

     For a held `domain_transfer` line whose `hold.accepts_new_registrant` is `true`: the registry
    refused the owner because it is not in the registry's own country. The new owner is checked against
    the registry's rules (`422 REGISTRY_DATA_REQUIRED`), then a one-time link, valid 48 hours, is mailed
    to the address of the owner the transfer has now. Nothing changes until that link is confirmed; a
    newer request replaces an older one. The default registrant and other domains keep their owner. At
    most 5 requests per line per hour (`429`). A line not held for its owner is a `409`. Only the
    account owner may ask (`403` for every other member and for API keys).

    Args:
        order_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        line_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (OrderLineRegistrantRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | OrderLineRegistrantRequested]
    """

    kwargs = _get_kwargs(
        order_id=order_id,
        line_id=line_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    order_id: UUID,
    line_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: OrderLineRegistrantRequest,
) -> Error | OrderLineRegistrantRequested | None:
    """Ask for a new owner on your held domain transfer.

     For a held `domain_transfer` line whose `hold.accepts_new_registrant` is `true`: the registry
    refused the owner because it is not in the registry's own country. The new owner is checked against
    the registry's rules (`422 REGISTRY_DATA_REQUIRED`), then a one-time link, valid 48 hours, is mailed
    to the address of the owner the transfer has now. Nothing changes until that link is confirmed; a
    newer request replaces an older one. The default registrant and other domains keep their owner. At
    most 5 requests per line per hour (`429`). A line not held for its owner is a `409`. Only the
    account owner may ask (`403` for every other member and for API keys).

    Args:
        order_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        line_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (OrderLineRegistrantRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | OrderLineRegistrantRequested
    """

    return sync_detailed(
        order_id=order_id,
        line_id=line_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    order_id: UUID,
    line_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: OrderLineRegistrantRequest,
) -> Response[Error | OrderLineRegistrantRequested]:
    """Ask for a new owner on your held domain transfer.

     For a held `domain_transfer` line whose `hold.accepts_new_registrant` is `true`: the registry
    refused the owner because it is not in the registry's own country. The new owner is checked against
    the registry's rules (`422 REGISTRY_DATA_REQUIRED`), then a one-time link, valid 48 hours, is mailed
    to the address of the owner the transfer has now. Nothing changes until that link is confirmed; a
    newer request replaces an older one. The default registrant and other domains keep their owner. At
    most 5 requests per line per hour (`429`). A line not held for its owner is a `409`. Only the
    account owner may ask (`403` for every other member and for API keys).

    Args:
        order_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        line_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (OrderLineRegistrantRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | OrderLineRegistrantRequested]
    """

    kwargs = _get_kwargs(
        order_id=order_id,
        line_id=line_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    order_id: UUID,
    line_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: OrderLineRegistrantRequest,
) -> Error | OrderLineRegistrantRequested | None:
    """Ask for a new owner on your held domain transfer.

     For a held `domain_transfer` line whose `hold.accepts_new_registrant` is `true`: the registry
    refused the owner because it is not in the registry's own country. The new owner is checked against
    the registry's rules (`422 REGISTRY_DATA_REQUIRED`), then a one-time link, valid 48 hours, is mailed
    to the address of the owner the transfer has now. Nothing changes until that link is confirmed; a
    newer request replaces an older one. The default registrant and other domains keep their owner. At
    most 5 requests per line per hour (`429`). A line not held for its owner is a `409`. Only the
    account owner may ask (`403` for every other member and for API keys).

    Args:
        order_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        line_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (OrderLineRegistrantRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | OrderLineRegistrantRequested
    """

    return (
        await asyncio_detailed(
            order_id=order_id,
            line_id=line_id,
            client=client,
            body=body,
        )
    ).parsed
