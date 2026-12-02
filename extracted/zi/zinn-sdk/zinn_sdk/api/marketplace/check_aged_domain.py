from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.check_aged_domain_response_202 import CheckAgedDomainResponse202
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    domain_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/marketplace/aged-domains/{domain_id}/check".format(
            domain_id=quote(str(domain_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> CheckAgedDomainResponse202 | Error | None:
    if response.status_code == 202:
        response_202 = CheckAgedDomainResponse202.from_dict(response.json())

        return response_202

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
) -> Response[CheckAgedDomainResponse202 | Error]:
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
) -> Response[CheckAgedDomainResponse202 | Error]:
    """Ask the supplier now whether this domain is still for sale — in the background.

     s1014 DOMAINS. Answers at once with 202 and the `live` block; the check itself runs as a Temporal
    workflow (one per domain at a time — a second ask joins it) because the supplier can take ~35 s
    cold. Poll `getAgedDomain` until `live.checking` is false. An answer younger than the shop settings'
    `check_fresh_seconds` (default 120, V1's) is reused without a new call. `sold` takes the domain off
    sale at once; `unknown` (the supplier did not answer) never does. Our own stock answers `available`
    without a supplier call.

    Args:
        domain_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CheckAgedDomainResponse202 | Error]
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
) -> CheckAgedDomainResponse202 | Error | None:
    """Ask the supplier now whether this domain is still for sale — in the background.

     s1014 DOMAINS. Answers at once with 202 and the `live` block; the check itself runs as a Temporal
    workflow (one per domain at a time — a second ask joins it) because the supplier can take ~35 s
    cold. Poll `getAgedDomain` until `live.checking` is false. An answer younger than the shop settings'
    `check_fresh_seconds` (default 120, V1's) is reused without a new call. `sold` takes the domain off
    sale at once; `unknown` (the supplier did not answer) never does. Our own stock answers `available`
    without a supplier call.

    Args:
        domain_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CheckAgedDomainResponse202 | Error
    """

    return sync_detailed(
        domain_id=domain_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[CheckAgedDomainResponse202 | Error]:
    """Ask the supplier now whether this domain is still for sale — in the background.

     s1014 DOMAINS. Answers at once with 202 and the `live` block; the check itself runs as a Temporal
    workflow (one per domain at a time — a second ask joins it) because the supplier can take ~35 s
    cold. Poll `getAgedDomain` until `live.checking` is false. An answer younger than the shop settings'
    `check_fresh_seconds` (default 120, V1's) is reused without a new call. `sold` takes the domain off
    sale at once; `unknown` (the supplier did not answer) never does. Our own stock answers `available`
    without a supplier call.

    Args:
        domain_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CheckAgedDomainResponse202 | Error]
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
) -> CheckAgedDomainResponse202 | Error | None:
    """Ask the supplier now whether this domain is still for sale — in the background.

     s1014 DOMAINS. Answers at once with 202 and the `live` block; the check itself runs as a Temporal
    workflow (one per domain at a time — a second ask joins it) because the supplier can take ~35 s
    cold. Poll `getAgedDomain` until `live.checking` is false. An answer younger than the shop settings'
    `check_fresh_seconds` (default 120, V1's) is reused without a new call. `sold` takes the domain off
    sale at once; `unknown` (the supplier did not answer) never does. Our own stock answers `available`
    without a supplier call.

    Args:
        domain_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CheckAgedDomainResponse202 | Error
    """

    return (
        await asyncio_detailed(
            domain_id=domain_id,
            client=client,
        )
    ).parsed
