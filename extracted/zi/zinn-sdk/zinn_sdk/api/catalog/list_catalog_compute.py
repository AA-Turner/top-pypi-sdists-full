from http import HTTPStatus
from typing import Any, cast

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_catalog_compute_response_200 import ListCatalogComputeResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    if_none_match: str | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(if_none_match, Unset):
        headers["If-None-Match"] = str(if_none_match)

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/catalog/compute",
    }

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | Error | ListCatalogComputeResponse200 | None:
    if response.status_code == 200:
        response_200 = ListCatalogComputeResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 304:
        response_304 = cast(Any, None)
        return response_304

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Any | Error | ListCatalogComputeResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    if_none_match: str | Unset = UNSET,
) -> Response[Any | Error | ListCatalogComputeResponse200]:
    """List the sellable cloud machine sizes.

     Every Zinn® Cloud size a customer may buy, with **every cadence it is priced at**, read straight
    from the catalogue rows an operator edits in admin. **Public** — no authentication, no tenant, no
    principal — and cacheable exactly like `listCatalogPlans` (strong `ETag` + `max-age=60`).

    **This is not `getComputeCatalogue` made public, and it deliberately cannot become it.** That
    endpoint (`GET /v1/compute/catalogue`, `sites.view`) reads the provider matrix, which is an org-
    scoped live call to the vendor with the org's own credentials. This one is a pure read of our own
    plan and price rows, which is why it can be served to a logged-out visitor at all. The corollary is
    part of the contract: **this endpoint returns no providers and no data centres.** Both are defaulted
    server-side at checkout, once an org exists to read them with.

    Only sizes that can actually be **bought** are listed. A size with no vendor spec token, or with no
    price at any sellable cadence, is one the cart refuses — listing it would be a configurator that
    offers a size and then answers `422`.

    Returned **whole, not cursor-paginated**, matching `listCatalogPlans`: a configurator needs every
    size at once to render a comparison, not 50 at a time.

    Args:
        if_none_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error | ListCatalogComputeResponse200]
    """

    kwargs = _get_kwargs(
        if_none_match=if_none_match,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    if_none_match: str | Unset = UNSET,
) -> Any | Error | ListCatalogComputeResponse200 | None:
    """List the sellable cloud machine sizes.

     Every Zinn® Cloud size a customer may buy, with **every cadence it is priced at**, read straight
    from the catalogue rows an operator edits in admin. **Public** — no authentication, no tenant, no
    principal — and cacheable exactly like `listCatalogPlans` (strong `ETag` + `max-age=60`).

    **This is not `getComputeCatalogue` made public, and it deliberately cannot become it.** That
    endpoint (`GET /v1/compute/catalogue`, `sites.view`) reads the provider matrix, which is an org-
    scoped live call to the vendor with the org's own credentials. This one is a pure read of our own
    plan and price rows, which is why it can be served to a logged-out visitor at all. The corollary is
    part of the contract: **this endpoint returns no providers and no data centres.** Both are defaulted
    server-side at checkout, once an org exists to read them with.

    Only sizes that can actually be **bought** are listed. A size with no vendor spec token, or with no
    price at any sellable cadence, is one the cart refuses — listing it would be a configurator that
    offers a size and then answers `422`.

    Returned **whole, not cursor-paginated**, matching `listCatalogPlans`: a configurator needs every
    size at once to render a comparison, not 50 at a time.

    Args:
        if_none_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error | ListCatalogComputeResponse200
    """

    return sync_detailed(
        client=client,
        if_none_match=if_none_match,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    if_none_match: str | Unset = UNSET,
) -> Response[Any | Error | ListCatalogComputeResponse200]:
    """List the sellable cloud machine sizes.

     Every Zinn® Cloud size a customer may buy, with **every cadence it is priced at**, read straight
    from the catalogue rows an operator edits in admin. **Public** — no authentication, no tenant, no
    principal — and cacheable exactly like `listCatalogPlans` (strong `ETag` + `max-age=60`).

    **This is not `getComputeCatalogue` made public, and it deliberately cannot become it.** That
    endpoint (`GET /v1/compute/catalogue`, `sites.view`) reads the provider matrix, which is an org-
    scoped live call to the vendor with the org's own credentials. This one is a pure read of our own
    plan and price rows, which is why it can be served to a logged-out visitor at all. The corollary is
    part of the contract: **this endpoint returns no providers and no data centres.** Both are defaulted
    server-side at checkout, once an org exists to read them with.

    Only sizes that can actually be **bought** are listed. A size with no vendor spec token, or with no
    price at any sellable cadence, is one the cart refuses — listing it would be a configurator that
    offers a size and then answers `422`.

    Returned **whole, not cursor-paginated**, matching `listCatalogPlans`: a configurator needs every
    size at once to render a comparison, not 50 at a time.

    Args:
        if_none_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error | ListCatalogComputeResponse200]
    """

    kwargs = _get_kwargs(
        if_none_match=if_none_match,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    if_none_match: str | Unset = UNSET,
) -> Any | Error | ListCatalogComputeResponse200 | None:
    """List the sellable cloud machine sizes.

     Every Zinn® Cloud size a customer may buy, with **every cadence it is priced at**, read straight
    from the catalogue rows an operator edits in admin. **Public** — no authentication, no tenant, no
    principal — and cacheable exactly like `listCatalogPlans` (strong `ETag` + `max-age=60`).

    **This is not `getComputeCatalogue` made public, and it deliberately cannot become it.** That
    endpoint (`GET /v1/compute/catalogue`, `sites.view`) reads the provider matrix, which is an org-
    scoped live call to the vendor with the org's own credentials. This one is a pure read of our own
    plan and price rows, which is why it can be served to a logged-out visitor at all. The corollary is
    part of the contract: **this endpoint returns no providers and no data centres.** Both are defaulted
    server-side at checkout, once an org exists to read them with.

    Only sizes that can actually be **bought** are listed. A size with no vendor spec token, or with no
    price at any sellable cadence, is one the cart refuses — listing it would be a configurator that
    offers a size and then answers `422`.

    Returned **whole, not cursor-paginated**, matching `listCatalogPlans`: a configurator needs every
    size at once to render a comparison, not 50 at a time.

    Args:
        if_none_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error | ListCatalogComputeResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            if_none_match=if_none_match,
        )
    ).parsed
