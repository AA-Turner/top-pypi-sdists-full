from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.reveal_aged_domain_transfer_code_response_200 import RevealAgedDomainTransferCodeResponse200
from ...types import Response


def _get_kwargs(
    order_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/marketplace/aged-domain-orders/{order_id}/transfer-code".format(
            order_id=quote(str(order_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | RevealAgedDomainTransferCodeResponse200 | None:
    if response.status_code == 200:
        response_200 = RevealAgedDomainTransferCodeResponse200.from_dict(response.json())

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
) -> Response[Error | RevealAgedDomainTransferCodeResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    order_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | RevealAgedDomainTransferCodeResponse200]:
    """The transfer code of an aged domain I asked to receive as a code.

     AGEDORDER r3 (owner 2026-12-14). Only for an order of the caller's org whose destination is `code`
    and whose code staff have entered; `404` otherwise (including another org's order). A POST that
    reads, like `POST /v1/domains/{domainId}/auth-code`: never cached or prefetched. Requires
    `domains.dns.manage`. Audit-logged (`marketplace.aged_domain_code_read`, never the code).

    Args:
        order_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RevealAgedDomainTransferCodeResponse200]
    """

    kwargs = _get_kwargs(
        order_id=order_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    order_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | RevealAgedDomainTransferCodeResponse200 | None:
    """The transfer code of an aged domain I asked to receive as a code.

     AGEDORDER r3 (owner 2026-12-14). Only for an order of the caller's org whose destination is `code`
    and whose code staff have entered; `404` otherwise (including another org's order). A POST that
    reads, like `POST /v1/domains/{domainId}/auth-code`: never cached or prefetched. Requires
    `domains.dns.manage`. Audit-logged (`marketplace.aged_domain_code_read`, never the code).

    Args:
        order_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RevealAgedDomainTransferCodeResponse200
    """

    return sync_detailed(
        order_id=order_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    order_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | RevealAgedDomainTransferCodeResponse200]:
    """The transfer code of an aged domain I asked to receive as a code.

     AGEDORDER r3 (owner 2026-12-14). Only for an order of the caller's org whose destination is `code`
    and whose code staff have entered; `404` otherwise (including another org's order). A POST that
    reads, like `POST /v1/domains/{domainId}/auth-code`: never cached or prefetched. Requires
    `domains.dns.manage`. Audit-logged (`marketplace.aged_domain_code_read`, never the code).

    Args:
        order_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RevealAgedDomainTransferCodeResponse200]
    """

    kwargs = _get_kwargs(
        order_id=order_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    order_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | RevealAgedDomainTransferCodeResponse200 | None:
    """The transfer code of an aged domain I asked to receive as a code.

     AGEDORDER r3 (owner 2026-12-14). Only for an order of the caller's org whose destination is `code`
    and whose code staff have entered; `404` otherwise (including another org's order). A POST that
    reads, like `POST /v1/domains/{domainId}/auth-code`: never cached or prefetched. Requires
    `domains.dns.manage`. Audit-logged (`marketplace.aged_domain_code_read`, never the code).

    Args:
        order_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RevealAgedDomainTransferCodeResponse200
    """

    return (
        await asyncio_detailed(
            order_id=order_id,
            client=client,
        )
    ).parsed
