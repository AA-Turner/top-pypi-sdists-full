from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.domain_search_results import DomainSearchResults
from ...models.error import Error
from ...models.public_domain_search_request import PublicDomainSearchRequest
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: PublicDomainSearchRequest,
    currency: str | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    params: dict[str, Any] = {}

    params["currency"] = currency

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/public/domains/search",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> DomainSearchResults | Error | None:
    if response.status_code == 200:
        response_200 = DomainSearchResults.from_dict(response.json())

        return response_200

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[DomainSearchResults | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PublicDomainSearchRequest,
    currency: str | Unset = UNSET,
) -> Response[DomainSearchResults | Error]:
    """Search domain availability without an account.

     The guest half of `searchDomains`. Applies the **same selling rules** as the authenticated endpoint
    — a name is only tokenised when it is available, in a TLD we offer, registrable as a bare `SLD.TLD`,
    and priced (a premium name is priced from the registrar's live quote plus margin) — but checks at
    most **5** candidate extensions per request rather than 64, because every miss is a call to a paid
    registrar API made on behalf of an anonymous visitor. That limit bounds what the **caller asks
    for**; a bare name with no `tlds` expands to the curated default set (see
    `PublicDomainSearchRequest.tlds`) and is always inside it. Prices are returned in the currency
    requested by `X-Zinn-Currency` where one is available. The `token` on an available result is what
    `addPublicCartItem` requires. A `query` that cannot be a domain name is `422`
    (`refusal.domains.domainName`), exactly as on `searchDomains`.

    Args:
        currency (str | Unset):
        body (PublicDomainSearchRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DomainSearchResults | Error]
    """

    kwargs = _get_kwargs(
        body=body,
        currency=currency,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: PublicDomainSearchRequest,
    currency: str | Unset = UNSET,
) -> DomainSearchResults | Error | None:
    """Search domain availability without an account.

     The guest half of `searchDomains`. Applies the **same selling rules** as the authenticated endpoint
    — a name is only tokenised when it is available, in a TLD we offer, registrable as a bare `SLD.TLD`,
    and priced (a premium name is priced from the registrar's live quote plus margin) — but checks at
    most **5** candidate extensions per request rather than 64, because every miss is a call to a paid
    registrar API made on behalf of an anonymous visitor. That limit bounds what the **caller asks
    for**; a bare name with no `tlds` expands to the curated default set (see
    `PublicDomainSearchRequest.tlds`) and is always inside it. Prices are returned in the currency
    requested by `X-Zinn-Currency` where one is available. The `token` on an available result is what
    `addPublicCartItem` requires. A `query` that cannot be a domain name is `422`
    (`refusal.domains.domainName`), exactly as on `searchDomains`.

    Args:
        currency (str | Unset):
        body (PublicDomainSearchRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DomainSearchResults | Error
    """

    return sync_detailed(
        client=client,
        body=body,
        currency=currency,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PublicDomainSearchRequest,
    currency: str | Unset = UNSET,
) -> Response[DomainSearchResults | Error]:
    """Search domain availability without an account.

     The guest half of `searchDomains`. Applies the **same selling rules** as the authenticated endpoint
    — a name is only tokenised when it is available, in a TLD we offer, registrable as a bare `SLD.TLD`,
    and priced (a premium name is priced from the registrar's live quote plus margin) — but checks at
    most **5** candidate extensions per request rather than 64, because every miss is a call to a paid
    registrar API made on behalf of an anonymous visitor. That limit bounds what the **caller asks
    for**; a bare name with no `tlds` expands to the curated default set (see
    `PublicDomainSearchRequest.tlds`) and is always inside it. Prices are returned in the currency
    requested by `X-Zinn-Currency` where one is available. The `token` on an available result is what
    `addPublicCartItem` requires. A `query` that cannot be a domain name is `422`
    (`refusal.domains.domainName`), exactly as on `searchDomains`.

    Args:
        currency (str | Unset):
        body (PublicDomainSearchRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DomainSearchResults | Error]
    """

    kwargs = _get_kwargs(
        body=body,
        currency=currency,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: PublicDomainSearchRequest,
    currency: str | Unset = UNSET,
) -> DomainSearchResults | Error | None:
    """Search domain availability without an account.

     The guest half of `searchDomains`. Applies the **same selling rules** as the authenticated endpoint
    — a name is only tokenised when it is available, in a TLD we offer, registrable as a bare `SLD.TLD`,
    and priced (a premium name is priced from the registrar's live quote plus margin) — but checks at
    most **5** candidate extensions per request rather than 64, because every miss is a call to a paid
    registrar API made on behalf of an anonymous visitor. That limit bounds what the **caller asks
    for**; a bare name with no `tlds` expands to the curated default set (see
    `PublicDomainSearchRequest.tlds`) and is always inside it. Prices are returned in the currency
    requested by `X-Zinn-Currency` where one is available. The `token` on an available result is what
    `addPublicCartItem` requires. A `query` that cannot be a domain name is `422`
    (`refusal.domains.domainName`), exactly as on `searchDomains`.

    Args:
        currency (str | Unset):
        body (PublicDomainSearchRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DomainSearchResults | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            currency=currency,
        )
    ).parsed
