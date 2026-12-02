from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.included_domain_release import IncludedDomainRelease
from ...types import Response


def _get_kwargs(
    domain_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/domains/{domain_id}/included-release".format(
            domain_id=quote(str(domain_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | IncludedDomainRelease | None:
    if response.status_code == 200:
        response_200 = IncludedDomainRelease.from_dict(response.json())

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
) -> Response[Error | IncludedDomainRelease]:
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
) -> Response[Error | IncludedDomainRelease]:
    """Show a free domain's 12-month stay term and its release price.

     A domain claimed free with a yearly plan stays with us for 12 months from the claim (owner ruling
    A012, P1-102). This read shows the date and the release price, the domain's normal first-year price
    in integer minor units, BEFORE anything is paid. `included: false` means the domain was never
    claimed free and is never held. Cancelling the plan or turning its renewal off never deletes or
    suspends the domain: it keeps working and simply cannot move to another registrar until the date,
    unless the release price is paid. After the 12 months it moves freely at no cost. The same term
    binds a domain transferred in free (P6d-035, `source: transfer`): leaving within 12 months of the
    transfer first repays the transfer fee we covered. Requires `sites.view`.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | IncludedDomainRelease]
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
) -> Error | IncludedDomainRelease | None:
    """Show a free domain's 12-month stay term and its release price.

     A domain claimed free with a yearly plan stays with us for 12 months from the claim (owner ruling
    A012, P1-102). This read shows the date and the release price, the domain's normal first-year price
    in integer minor units, BEFORE anything is paid. `included: false` means the domain was never
    claimed free and is never held. Cancelling the plan or turning its renewal off never deletes or
    suspends the domain: it keeps working and simply cannot move to another registrar until the date,
    unless the release price is paid. After the 12 months it moves freely at no cost. The same term
    binds a domain transferred in free (P6d-035, `source: transfer`): leaving within 12 months of the
    transfer first repays the transfer fee we covered. Requires `sites.view`.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | IncludedDomainRelease
    """

    return sync_detailed(
        domain_id=domain_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | IncludedDomainRelease]:
    """Show a free domain's 12-month stay term and its release price.

     A domain claimed free with a yearly plan stays with us for 12 months from the claim (owner ruling
    A012, P1-102). This read shows the date and the release price, the domain's normal first-year price
    in integer minor units, BEFORE anything is paid. `included: false` means the domain was never
    claimed free and is never held. Cancelling the plan or turning its renewal off never deletes or
    suspends the domain: it keeps working and simply cannot move to another registrar until the date,
    unless the release price is paid. After the 12 months it moves freely at no cost. The same term
    binds a domain transferred in free (P6d-035, `source: transfer`): leaving within 12 months of the
    transfer first repays the transfer fee we covered. Requires `sites.view`.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | IncludedDomainRelease]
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
) -> Error | IncludedDomainRelease | None:
    """Show a free domain's 12-month stay term and its release price.

     A domain claimed free with a yearly plan stays with us for 12 months from the claim (owner ruling
    A012, P1-102). This read shows the date and the release price, the domain's normal first-year price
    in integer minor units, BEFORE anything is paid. `included: false` means the domain was never
    claimed free and is never held. Cancelling the plan or turning its renewal off never deletes or
    suspends the domain: it keeps working and simply cannot move to another registrar until the date,
    unless the release price is paid. After the 12 months it moves freely at no cost. The same term
    binds a domain transferred in free (P6d-035, `source: transfer`): leaving within 12 months of the
    transfer first repays the transfer fee we covered. Requires `sites.view`.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | IncludedDomainRelease
    """

    return (
        await asyncio_detailed(
            domain_id=domain_id,
            client=client,
        )
    ).parsed
