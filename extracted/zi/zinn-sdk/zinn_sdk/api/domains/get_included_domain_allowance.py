from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.included_domain_allowance import IncludedDomainAllowance
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/domains/included-allowance",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | IncludedDomainAllowance | None:
    if response.status_code == 200:
        response_200 = IncludedDomainAllowance.from_dict(response.json())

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
) -> Response[Error | IncludedDomainAllowance]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | IncludedDomainAllowance]:
    """How many free domains the organization has left to claim, and on which endings.

     The one read behind the Domains screen's "you have a free domain to claim" notice, the add-site
    wizard's domain offer, the home card and the MCP tool `domain_free_allowance` (P1-105). `remaining`
    is summed over every live plan, net of a free domain claimed on a plan since cancelled (it holds the
    next plan's slot for 12 months); `-1` with `unlimited: true` is a staff grant. Only a yearly term
    grants a free domain (owner ruling A012), and a claimed domain stays with us for `lock_months`
    unless its normal first-year price is paid (`getDomainIncludedRelease`). **Reports rather than
    refuses**: an organization with no plan gets `remaining: 0`. Claim it through the normal domain
    search and order, which applies the allowance at checkout. Requires `sites.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | IncludedDomainAllowance]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Error | IncludedDomainAllowance | None:
    """How many free domains the organization has left to claim, and on which endings.

     The one read behind the Domains screen's "you have a free domain to claim" notice, the add-site
    wizard's domain offer, the home card and the MCP tool `domain_free_allowance` (P1-105). `remaining`
    is summed over every live plan, net of a free domain claimed on a plan since cancelled (it holds the
    next plan's slot for 12 months); `-1` with `unlimited: true` is a staff grant. Only a yearly term
    grants a free domain (owner ruling A012), and a claimed domain stays with us for `lock_months`
    unless its normal first-year price is paid (`getDomainIncludedRelease`). **Reports rather than
    refuses**: an organization with no plan gets `remaining: 0`. Claim it through the normal domain
    search and order, which applies the allowance at checkout. Requires `sites.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | IncludedDomainAllowance
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | IncludedDomainAllowance]:
    """How many free domains the organization has left to claim, and on which endings.

     The one read behind the Domains screen's "you have a free domain to claim" notice, the add-site
    wizard's domain offer, the home card and the MCP tool `domain_free_allowance` (P1-105). `remaining`
    is summed over every live plan, net of a free domain claimed on a plan since cancelled (it holds the
    next plan's slot for 12 months); `-1` with `unlimited: true` is a staff grant. Only a yearly term
    grants a free domain (owner ruling A012), and a claimed domain stays with us for `lock_months`
    unless its normal first-year price is paid (`getDomainIncludedRelease`). **Reports rather than
    refuses**: an organization with no plan gets `remaining: 0`. Claim it through the normal domain
    search and order, which applies the allowance at checkout. Requires `sites.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | IncludedDomainAllowance]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Error | IncludedDomainAllowance | None:
    """How many free domains the organization has left to claim, and on which endings.

     The one read behind the Domains screen's "you have a free domain to claim" notice, the add-site
    wizard's domain offer, the home card and the MCP tool `domain_free_allowance` (P1-105). `remaining`
    is summed over every live plan, net of a free domain claimed on a plan since cancelled (it holds the
    next plan's slot for 12 months); `-1` with `unlimited: true` is a staff grant. Only a yearly term
    grants a free domain (owner ruling A012), and a claimed domain stays with us for `lock_months`
    unless its normal first-year price is paid (`getDomainIncludedRelease`). **Reports rather than
    refuses**: an organization with no plan gets `remaining: 0`. Claim it through the normal domain
    search and order, which applies the allowance at checkout. Requires `sites.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | IncludedDomainAllowance
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
        )
    ).parsed
