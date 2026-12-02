from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.domain_index_check import DomainIndexCheck
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    domain_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/domains/{domain_id}/index-check/run".format(
            domain_id=quote(str(domain_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> DomainIndexCheck | Error | None:
    if response.status_code == 200:
        response_200 = DomainIndexCheck.from_dict(response.json())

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
) -> Response[DomainIndexCheck | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[DomainIndexCheck | Error]:
    """Run a fresh search-index check for a domain.

     Calls the upstream provider and stores a new check, then returns it in the same shape as the GET.
    **Consumes provider allowance on every call**, so it is driven by an explicit user action or the
    scheduled sweep — never by rendering a page.

    Returns 503 when the provider is unreachable, unconfigured, or the allowance is exhausted. In every
    one of those cases the previously stored reading is left untouched and still served by the GET — a
    failed check never writes a negative result.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DomainIndexCheck | Error]
    """

    kwargs = _get_kwargs(
        domain_id=domain_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> DomainIndexCheck | Error | None:
    """Run a fresh search-index check for a domain.

     Calls the upstream provider and stores a new check, then returns it in the same shape as the GET.
    **Consumes provider allowance on every call**, so it is driven by an explicit user action or the
    scheduled sweep — never by rendering a page.

    Returns 503 when the provider is unreachable, unconfigured, or the allowance is exhausted. In every
    one of those cases the previously stored reading is left untouched and still served by the GET — a
    failed check never writes a negative result.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DomainIndexCheck | Error
    """

    return sync_detailed(
        domain_id=domain_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[DomainIndexCheck | Error]:
    """Run a fresh search-index check for a domain.

     Calls the upstream provider and stores a new check, then returns it in the same shape as the GET.
    **Consumes provider allowance on every call**, so it is driven by an explicit user action or the
    scheduled sweep — never by rendering a page.

    Returns 503 when the provider is unreachable, unconfigured, or the allowance is exhausted. In every
    one of those cases the previously stored reading is left untouched and still served by the GET — a
    failed check never writes a negative result.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DomainIndexCheck | Error]
    """

    kwargs = _get_kwargs(
        domain_id=domain_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> DomainIndexCheck | Error | None:
    """Run a fresh search-index check for a domain.

     Calls the upstream provider and stores a new check, then returns it in the same shape as the GET.
    **Consumes provider allowance on every call**, so it is driven by an explicit user action or the
    scheduled sweep — never by rendering a page.

    Returns 503 when the provider is unreachable, unconfigured, or the allowance is exhausted. In every
    one of those cases the previously stored reading is left untouched and still served by the GET — a
    failed check never writes a negative result.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DomainIndexCheck | Error
    """

    return (
        await asyncio_detailed(
            domain_id=domain_id,
            client=client,
        )
    ).parsed
