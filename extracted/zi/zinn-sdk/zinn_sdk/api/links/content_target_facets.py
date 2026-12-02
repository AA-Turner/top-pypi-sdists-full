from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.content_target_facets import ContentTargetFacets
from ...models.content_target_facets_suitability import ContentTargetFacetsSuitability
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
    q: str | Unset = UNSET,
    suitability: ContentTargetFacetsSuitability | Unset = UNSET,
    product_line: str | Unset = UNSET,
    stack_type: str | Unset = UNSET,
    group_id: UUID | Unset = UNSET,
    cms: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params["q"] = q

    json_suitability: str | Unset = UNSET
    if not isinstance(suitability, Unset):
        json_suitability = suitability.value

    params["suitability"] = json_suitability

    params["product_line"] = product_line

    params["stack_type"] = stack_type

    json_group_id: str | Unset = UNSET
    if not isinstance(group_id, Unset):
        json_group_id = str(group_id)
    params["group_id"] = json_group_id

    params["cms"] = cms

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/content/targets/facets",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ContentTargetFacets | Error | None:
    if response.status_code == 200:
        response_200 = ContentTargetFacets.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ContentTargetFacets | Error]:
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
    q: str | Unset = UNSET,
    suitability: ContentTargetFacetsSuitability | Unset = UNSET,
    product_line: str | Unset = UNSET,
    stack_type: str | Unset = UNSET,
    group_id: UUID | Unset = UNSET,
    cms: str | Unset = UNSET,
) -> Response[ContentTargetFacets | Error]:
    """Filter counts over the whole matching set, not the current page.

     Counts per suitability, product line, CMS and site group, computed over **every** site matching the
    current filters. Gated on `links.view`.

    ⭐ This is what makes "select all 214 matching" a number a customer can trust rather than an
    extrapolation from the 50 rows on screen. It accepts the same filter parameters as
    `listContentTargets`.

    ⛔ The `unknown` count **includes every site that has never been probed**. A facet that counted only
    stored rows would report `unknown: 0` on an estate where nothing had been checked — a blind
    instrument reporting that everything is fine.

    Args:
        org_id (UUID | Unset):
        q (str | Unset):
        suitability (ContentTargetFacetsSuitability | Unset):
        product_line (str | Unset):
        stack_type (str | Unset):
        group_id (UUID | Unset):
        cms (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContentTargetFacets | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        q=q,
        suitability=suitability,
        product_line=product_line,
        stack_type=stack_type,
        group_id=group_id,
        cms=cms,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    q: str | Unset = UNSET,
    suitability: ContentTargetFacetsSuitability | Unset = UNSET,
    product_line: str | Unset = UNSET,
    stack_type: str | Unset = UNSET,
    group_id: UUID | Unset = UNSET,
    cms: str | Unset = UNSET,
) -> ContentTargetFacets | Error | None:
    """Filter counts over the whole matching set, not the current page.

     Counts per suitability, product line, CMS and site group, computed over **every** site matching the
    current filters. Gated on `links.view`.

    ⭐ This is what makes "select all 214 matching" a number a customer can trust rather than an
    extrapolation from the 50 rows on screen. It accepts the same filter parameters as
    `listContentTargets`.

    ⛔ The `unknown` count **includes every site that has never been probed**. A facet that counted only
    stored rows would report `unknown: 0` on an estate where nothing had been checked — a blind
    instrument reporting that everything is fine.

    Args:
        org_id (UUID | Unset):
        q (str | Unset):
        suitability (ContentTargetFacetsSuitability | Unset):
        product_line (str | Unset):
        stack_type (str | Unset):
        group_id (UUID | Unset):
        cms (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContentTargetFacets | Error
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
        q=q,
        suitability=suitability,
        product_line=product_line,
        stack_type=stack_type,
        group_id=group_id,
        cms=cms,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    q: str | Unset = UNSET,
    suitability: ContentTargetFacetsSuitability | Unset = UNSET,
    product_line: str | Unset = UNSET,
    stack_type: str | Unset = UNSET,
    group_id: UUID | Unset = UNSET,
    cms: str | Unset = UNSET,
) -> Response[ContentTargetFacets | Error]:
    """Filter counts over the whole matching set, not the current page.

     Counts per suitability, product line, CMS and site group, computed over **every** site matching the
    current filters. Gated on `links.view`.

    ⭐ This is what makes "select all 214 matching" a number a customer can trust rather than an
    extrapolation from the 50 rows on screen. It accepts the same filter parameters as
    `listContentTargets`.

    ⛔ The `unknown` count **includes every site that has never been probed**. A facet that counted only
    stored rows would report `unknown: 0` on an estate where nothing had been checked — a blind
    instrument reporting that everything is fine.

    Args:
        org_id (UUID | Unset):
        q (str | Unset):
        suitability (ContentTargetFacetsSuitability | Unset):
        product_line (str | Unset):
        stack_type (str | Unset):
        group_id (UUID | Unset):
        cms (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContentTargetFacets | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        q=q,
        suitability=suitability,
        product_line=product_line,
        stack_type=stack_type,
        group_id=group_id,
        cms=cms,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    q: str | Unset = UNSET,
    suitability: ContentTargetFacetsSuitability | Unset = UNSET,
    product_line: str | Unset = UNSET,
    stack_type: str | Unset = UNSET,
    group_id: UUID | Unset = UNSET,
    cms: str | Unset = UNSET,
) -> ContentTargetFacets | Error | None:
    """Filter counts over the whole matching set, not the current page.

     Counts per suitability, product line, CMS and site group, computed over **every** site matching the
    current filters. Gated on `links.view`.

    ⭐ This is what makes "select all 214 matching" a number a customer can trust rather than an
    extrapolation from the 50 rows on screen. It accepts the same filter parameters as
    `listContentTargets`.

    ⛔ The `unknown` count **includes every site that has never been probed**. A facet that counted only
    stored rows would report `unknown: 0` on an estate where nothing had been checked — a blind
    instrument reporting that everything is fine.

    Args:
        org_id (UUID | Unset):
        q (str | Unset):
        suitability (ContentTargetFacetsSuitability | Unset):
        product_line (str | Unset):
        stack_type (str | Unset):
        group_id (UUID | Unset):
        cms (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContentTargetFacets | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
            q=q,
            suitability=suitability,
            product_line=product_line,
            stack_type=stack_type,
            group_id=group_id,
            cms=cms,
        )
    ).parsed
