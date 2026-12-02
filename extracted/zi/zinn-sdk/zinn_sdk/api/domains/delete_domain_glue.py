from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.delete_domain_glue_response_200 import DeleteDomainGlueResponse200
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    domain_id: UUID,
    host: str,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/v1/domains/{domain_id}/glue/{host}".format(
            domain_id=quote(str(domain_id), safe=""),
            host=quote(str(host), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> DeleteDomainGlueResponse200 | Error | None:
    if response.status_code == 200:
        response_200 = DeleteDomainGlueResponse200.from_dict(response.json())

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
) -> Response[DeleteDomainGlueResponse200 | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    domain_id: UUID,
    host: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[DeleteDomainGlueResponse200 | Error]:
    """Remove the glue record for one nameserver inside this domain.

     Requires `domains.dns.manage`. Refused with 409 `refusal.dns.glueInUse` while the domain's
    nameservers still name the host. Confirmed by reading the registry back. Audit-logged
    (`domain.glue.delete`).

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        host (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DeleteDomainGlueResponse200 | Error]
    """

    kwargs = _get_kwargs(
        domain_id=domain_id,
        host=host,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    domain_id: UUID,
    host: str,
    *,
    client: AuthenticatedClient | Client,
) -> DeleteDomainGlueResponse200 | Error | None:
    """Remove the glue record for one nameserver inside this domain.

     Requires `domains.dns.manage`. Refused with 409 `refusal.dns.glueInUse` while the domain's
    nameservers still name the host. Confirmed by reading the registry back. Audit-logged
    (`domain.glue.delete`).

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        host (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DeleteDomainGlueResponse200 | Error
    """

    return sync_detailed(
        domain_id=domain_id,
        host=host,
        client=client,
    ).parsed


async def asyncio_detailed(
    domain_id: UUID,
    host: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[DeleteDomainGlueResponse200 | Error]:
    """Remove the glue record for one nameserver inside this domain.

     Requires `domains.dns.manage`. Refused with 409 `refusal.dns.glueInUse` while the domain's
    nameservers still name the host. Confirmed by reading the registry back. Audit-logged
    (`domain.glue.delete`).

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        host (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DeleteDomainGlueResponse200 | Error]
    """

    kwargs = _get_kwargs(
        domain_id=domain_id,
        host=host,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    domain_id: UUID,
    host: str,
    *,
    client: AuthenticatedClient | Client,
) -> DeleteDomainGlueResponse200 | Error | None:
    """Remove the glue record for one nameserver inside this domain.

     Requires `domains.dns.manage`. Refused with 409 `refusal.dns.glueInUse` while the domain's
    nameservers still name the host. Confirmed by reading the registry back. Audit-logged
    (`domain.glue.delete`).

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        host (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DeleteDomainGlueResponse200 | Error
    """

    return (
        await asyncio_detailed(
            domain_id=domain_id,
            host=host,
            client=client,
        )
    ).parsed
