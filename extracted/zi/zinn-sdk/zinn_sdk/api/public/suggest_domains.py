from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.domain_search_results import DomainSearchResults
from ...models.domain_suggest_request import DomainSuggestRequest
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: DomainSuggestRequest,
    currency: str | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    params: dict[str, Any] = {}

    params["currency"] = currency

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/public/domains/suggest",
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
    body: DomainSuggestRequest,
    currency: str | Unset = UNSET,
) -> Response[DomainSearchResults | Error]:
    """Alternative domains worth offering alongside a search.

     The upsell grid. Ranked in tiers — **brand protection** (you are buying `acme.com`; somebody else
    buying `acme.net` can pass for you), then the **regional** extension for the visitor's country, then
    **same-intent** alternatives, then popular filler — and each row says which tier it came from, so a
    surface can make the argument rather than just list names.

    Every suggestion is priced and tokenised by **exactly the same code path as `searchPublicDomains`**:
    a grid price that came from anywhere else is a price the basket then refuses, at the moment the
    customer has already decided to buy.

    Its own endpoint rather than a field on the search response, because each suggestion is a paid
    registrar availability call: the primary result must not wait for the upsell, and the upsell must be
    skippable. It shares the search abuse budget — the two together are what one visitor's session costs
    us at the registrar. The visitor's country comes from Cloudflare's `CF-IPCountry`, an edge-set
    header the browser never sends, so no CORS allow-list entry is involved.

    Args:
        currency (str | Unset):
        body (DomainSuggestRequest):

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
    body: DomainSuggestRequest,
    currency: str | Unset = UNSET,
) -> DomainSearchResults | Error | None:
    """Alternative domains worth offering alongside a search.

     The upsell grid. Ranked in tiers — **brand protection** (you are buying `acme.com`; somebody else
    buying `acme.net` can pass for you), then the **regional** extension for the visitor's country, then
    **same-intent** alternatives, then popular filler — and each row says which tier it came from, so a
    surface can make the argument rather than just list names.

    Every suggestion is priced and tokenised by **exactly the same code path as `searchPublicDomains`**:
    a grid price that came from anywhere else is a price the basket then refuses, at the moment the
    customer has already decided to buy.

    Its own endpoint rather than a field on the search response, because each suggestion is a paid
    registrar availability call: the primary result must not wait for the upsell, and the upsell must be
    skippable. It shares the search abuse budget — the two together are what one visitor's session costs
    us at the registrar. The visitor's country comes from Cloudflare's `CF-IPCountry`, an edge-set
    header the browser never sends, so no CORS allow-list entry is involved.

    Args:
        currency (str | Unset):
        body (DomainSuggestRequest):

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
    body: DomainSuggestRequest,
    currency: str | Unset = UNSET,
) -> Response[DomainSearchResults | Error]:
    """Alternative domains worth offering alongside a search.

     The upsell grid. Ranked in tiers — **brand protection** (you are buying `acme.com`; somebody else
    buying `acme.net` can pass for you), then the **regional** extension for the visitor's country, then
    **same-intent** alternatives, then popular filler — and each row says which tier it came from, so a
    surface can make the argument rather than just list names.

    Every suggestion is priced and tokenised by **exactly the same code path as `searchPublicDomains`**:
    a grid price that came from anywhere else is a price the basket then refuses, at the moment the
    customer has already decided to buy.

    Its own endpoint rather than a field on the search response, because each suggestion is a paid
    registrar availability call: the primary result must not wait for the upsell, and the upsell must be
    skippable. It shares the search abuse budget — the two together are what one visitor's session costs
    us at the registrar. The visitor's country comes from Cloudflare's `CF-IPCountry`, an edge-set
    header the browser never sends, so no CORS allow-list entry is involved.

    Args:
        currency (str | Unset):
        body (DomainSuggestRequest):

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
    body: DomainSuggestRequest,
    currency: str | Unset = UNSET,
) -> DomainSearchResults | Error | None:
    """Alternative domains worth offering alongside a search.

     The upsell grid. Ranked in tiers — **brand protection** (you are buying `acme.com`; somebody else
    buying `acme.net` can pass for you), then the **regional** extension for the visitor's country, then
    **same-intent** alternatives, then popular filler — and each row says which tier it came from, so a
    surface can make the argument rather than just list names.

    Every suggestion is priced and tokenised by **exactly the same code path as `searchPublicDomains`**:
    a grid price that came from anywhere else is a price the basket then refuses, at the moment the
    customer has already decided to buy.

    Its own endpoint rather than a field on the search response, because each suggestion is a paid
    registrar availability call: the primary result must not wait for the upsell, and the upsell must be
    skippable. It shares the search abuse budget — the two together are what one visitor's session costs
    us at the registrar. The visitor's country comes from Cloudflare's `CF-IPCountry`, an edge-set
    header the browser never sends, so no CORS allow-list entry is involved.

    Args:
        currency (str | Unset):
        body (DomainSuggestRequest):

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
