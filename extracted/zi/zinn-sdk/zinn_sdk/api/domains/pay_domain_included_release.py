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
        "method": "post",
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

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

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
    """Pay a free domain's release price from Zinn® credit.

     Pays the release price shown by the GET from the org's Zinn® credit, after which the domain may be
    transferred away or have its transfer lock turned off at once. Idempotent: paying twice charges
    once. Never charges a card: when the credit does not cover the WHOLE price nothing is spent and the
    409 names the top-up. Audit-logged. Requires `domains.dns.manage` and `billing.payment.manage`.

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
    """Pay a free domain's release price from Zinn® credit.

     Pays the release price shown by the GET from the org's Zinn® credit, after which the domain may be
    transferred away or have its transfer lock turned off at once. Idempotent: paying twice charges
    once. Never charges a card: when the credit does not cover the WHOLE price nothing is spent and the
    409 names the top-up. Audit-logged. Requires `domains.dns.manage` and `billing.payment.manage`.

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
    """Pay a free domain's release price from Zinn® credit.

     Pays the release price shown by the GET from the org's Zinn® credit, after which the domain may be
    transferred away or have its transfer lock turned off at once. Idempotent: paying twice charges
    once. Never charges a card: when the credit does not cover the WHOLE price nothing is spent and the
    409 names the top-up. Audit-logged. Requires `domains.dns.manage` and `billing.payment.manage`.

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
    """Pay a free domain's release price from Zinn® credit.

     Pays the release price shown by the GET from the org's Zinn® credit, after which the domain may be
    transferred away or have its transfer lock turned off at once. Idempotent: paying twice charges
    once. Never charges a card: when the credit does not cover the WHOLE price nothing is spent and the
    409 names the top-up. Audit-logged. Requires `domains.dns.manage` and `billing.payment.manage`.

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
