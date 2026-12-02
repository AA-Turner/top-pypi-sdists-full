from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.aged_domain_public_summary import AgedDomainPublicSummary
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/public/aged-domains/summary",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AgedDomainPublicSummary | None:
    if response.status_code == 200:
        response_200 = AgedDomainPublicSummary.from_dict(response.json())

        return response_200

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AgedDomainPublicSummary]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[AgedDomainPublicSummary]:
    """The aged domains on sale, counted, with a masked sample (public).

     AGED1 (owner 2026-10-20) — what zinndigital.com/aged-domains renders: how many aged domains are on
    sale now, the lowest price, DR bands, the top TLDs and languages, and the ten highest-DR domains
    priced at or under USD 1,000. ⛔ No domain is NAMED — each sample row carries `masked_domain` (first
    and last letter, extension) — because the full list is signed-in only (`listAgedDomains`). Prices
    are the supplier list price with no markup (owner D55), integer USD minor units. Cached 15 minutes;
    no authentication.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgedDomainPublicSummary]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> AgedDomainPublicSummary | None:
    """The aged domains on sale, counted, with a masked sample (public).

     AGED1 (owner 2026-10-20) — what zinndigital.com/aged-domains renders: how many aged domains are on
    sale now, the lowest price, DR bands, the top TLDs and languages, and the ten highest-DR domains
    priced at or under USD 1,000. ⛔ No domain is NAMED — each sample row carries `masked_domain` (first
    and last letter, extension) — because the full list is signed-in only (`listAgedDomains`). Prices
    are the supplier list price with no markup (owner D55), integer USD minor units. Cached 15 minutes;
    no authentication.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgedDomainPublicSummary
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[AgedDomainPublicSummary]:
    """The aged domains on sale, counted, with a masked sample (public).

     AGED1 (owner 2026-10-20) — what zinndigital.com/aged-domains renders: how many aged domains are on
    sale now, the lowest price, DR bands, the top TLDs and languages, and the ten highest-DR domains
    priced at or under USD 1,000. ⛔ No domain is NAMED — each sample row carries `masked_domain` (first
    and last letter, extension) — because the full list is signed-in only (`listAgedDomains`). Prices
    are the supplier list price with no markup (owner D55), integer USD minor units. Cached 15 minutes;
    no authentication.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgedDomainPublicSummary]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> AgedDomainPublicSummary | None:
    """The aged domains on sale, counted, with a masked sample (public).

     AGED1 (owner 2026-10-20) — what zinndigital.com/aged-domains renders: how many aged domains are on
    sale now, the lowest price, DR bands, the top TLDs and languages, and the ten highest-DR domains
    priced at or under USD 1,000. ⛔ No domain is NAMED — each sample row carries `masked_domain` (first
    and last letter, extension) — because the full list is signed-in only (`listAgedDomains`). Prices
    are the supplier list price with no markup (owner D55), integer USD minor units. Cached 15 minutes;
    no authentication.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgedDomainPublicSummary
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
