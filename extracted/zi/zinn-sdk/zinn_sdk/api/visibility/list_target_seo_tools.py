from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.seo_target_tool_catalogue import SeoTargetToolCatalogue
from ...types import Response


def _get_kwargs(
    target_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/visibility/targets/{target_id}/seo-tools".format(
            target_id=quote(str(target_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SeoTargetToolCatalogue | None:
    if response.status_code == 200:
        response_200 = SeoTargetToolCatalogue.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SeoTargetToolCatalogue]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    target_id: UUID,
    *,
    client: AuthenticatedClient,
) -> Response[Error | SeoTargetToolCatalogue]:
    """The 14 credit tools, their prices and the balance, for one watch-list domain.

     The SAME catalogue and price rows the Zinn® SEO plugin reads (`listSeoProducts`), offered in the
    dashboard with no plugin connection: each tool, the unit it is billed in, that unit's price, the
    smallest charge a run can have and the organisation's Zinn® credit balance. Spends nothing.

    Args:
        target_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoTargetToolCatalogue]
    """

    kwargs = _get_kwargs(
        target_id=target_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    target_id: UUID,
    *,
    client: AuthenticatedClient,
) -> Error | SeoTargetToolCatalogue | None:
    """The 14 credit tools, their prices and the balance, for one watch-list domain.

     The SAME catalogue and price rows the Zinn® SEO plugin reads (`listSeoProducts`), offered in the
    dashboard with no plugin connection: each tool, the unit it is billed in, that unit's price, the
    smallest charge a run can have and the organisation's Zinn® credit balance. Spends nothing.

    Args:
        target_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoTargetToolCatalogue
    """

    return sync_detailed(
        target_id=target_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    target_id: UUID,
    *,
    client: AuthenticatedClient,
) -> Response[Error | SeoTargetToolCatalogue]:
    """The 14 credit tools, their prices and the balance, for one watch-list domain.

     The SAME catalogue and price rows the Zinn® SEO plugin reads (`listSeoProducts`), offered in the
    dashboard with no plugin connection: each tool, the unit it is billed in, that unit's price, the
    smallest charge a run can have and the organisation's Zinn® credit balance. Spends nothing.

    Args:
        target_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoTargetToolCatalogue]
    """

    kwargs = _get_kwargs(
        target_id=target_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    target_id: UUID,
    *,
    client: AuthenticatedClient,
) -> Error | SeoTargetToolCatalogue | None:
    """The 14 credit tools, their prices and the balance, for one watch-list domain.

     The SAME catalogue and price rows the Zinn® SEO plugin reads (`listSeoProducts`), offered in the
    dashboard with no plugin connection: each tool, the unit it is billed in, that unit's price, the
    smallest charge a run can have and the organisation's Zinn® credit balance. Spends nothing.

    Args:
        target_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoTargetToolCatalogue
    """

    return (
        await asyncio_detailed(
            target_id=target_id,
            client=client,
        )
    ).parsed
