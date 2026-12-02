from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_content_targets_cms import ListContentTargetsCms
from ...models.list_content_targets_suitability import ListContentTargetsSuitability
from ...models.site_target_page import SiteTargetPage
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
    q: str | Unset = UNSET,
    suitability: ListContentTargetsSuitability | Unset = UNSET,
    product_line: str | Unset = UNSET,
    stack_type: str | Unset = UNSET,
    group_id: UUID | Unset = UNSET,
    cms: ListContentTargetsCms | Unset = UNSET,
    requires: str | Unset = UNSET,
    limit: int | Unset = 50,
    offset: int | Unset = 0,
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

    json_cms: str | Unset = UNSET
    if not isinstance(cms, Unset):
        json_cms = cms.value

    params["cms"] = json_cms

    params["requires"] = requires

    params["limit"] = limit

    params["offset"] = offset

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/content/targets",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SiteTargetPage | None:
    if response.status_code == 200:
        response_200 = SiteTargetPage.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteTargetPage]:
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
    suitability: ListContentTargetsSuitability | Unset = UNSET,
    product_line: str | Unset = UNSET,
    stack_type: str | Unset = UNSET,
    group_id: UUID | Unset = UNSET,
    cms: ListContentTargetsCms | Unset = UNSET,
    requires: str | Unset = UNSET,
    limit: int | Unset = 50,
    offset: int | Unset = 0,
) -> Response[Error | SiteTargetPage]:
    """Which of your sites can receive a post, and why the rest cannot.

     Every live site in scope with its **suitability**: can it take an article, and — when it cannot —
    whose fact that is. Gated on `links.view`.

    ⛔⛔ `suitability` has five values and the difference between two of them is the whole point of this
    endpoint. `unsuitable` is **measured**: every adapter was asked which sites it claims and each one
    declined, so this kind of site genuinely has nowhere to put an article. `unknown` means **we could
    not determine it** — the box was unreachable, the credential has never been tested, or nothing has
    checked this site yet. A client MUST NOT render `unknown` as a refusal, MUST NOT silently exclude it
    from a selection, and SHOULD count it separately in any confirmation ("9 ready, 3 unchecked").
    Treating "we could not look" as "no" is the defect this endpoint exists to prevent.

    ⛔ This endpoint makes **no outbound calls**. Suitability is served from the last stored probe with
    `checkedAt` beside it, because probing every row of a 500-site page would be an uncached external
    call in an interactive path. `checkedAt: null` means never checked and MUST be shown as such, not as
    a fresh result. Use `probeContentTargets` to refresh.

    ⭐ `requires` takes capability ids a recipe needs; each row then carries `missingCapabilities`, so an
    editor can grey a site out and say what it cannot do. A site whose capabilities are not established
    reports **nothing** missing rather than everything missing — for the same reason `unknown` is not
    `unsuitable`.

    Args:
        org_id (UUID | Unset):
        q (str | Unset):
        suitability (ListContentTargetsSuitability | Unset):
        product_line (str | Unset):
        stack_type (str | Unset):
        group_id (UUID | Unset):
        cms (ListContentTargetsCms | Unset):
        requires (str | Unset):
        limit (int | Unset):  Default: 50.
        offset (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteTargetPage]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        q=q,
        suitability=suitability,
        product_line=product_line,
        stack_type=stack_type,
        group_id=group_id,
        cms=cms,
        requires=requires,
        limit=limit,
        offset=offset,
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
    suitability: ListContentTargetsSuitability | Unset = UNSET,
    product_line: str | Unset = UNSET,
    stack_type: str | Unset = UNSET,
    group_id: UUID | Unset = UNSET,
    cms: ListContentTargetsCms | Unset = UNSET,
    requires: str | Unset = UNSET,
    limit: int | Unset = 50,
    offset: int | Unset = 0,
) -> Error | SiteTargetPage | None:
    """Which of your sites can receive a post, and why the rest cannot.

     Every live site in scope with its **suitability**: can it take an article, and — when it cannot —
    whose fact that is. Gated on `links.view`.

    ⛔⛔ `suitability` has five values and the difference between two of them is the whole point of this
    endpoint. `unsuitable` is **measured**: every adapter was asked which sites it claims and each one
    declined, so this kind of site genuinely has nowhere to put an article. `unknown` means **we could
    not determine it** — the box was unreachable, the credential has never been tested, or nothing has
    checked this site yet. A client MUST NOT render `unknown` as a refusal, MUST NOT silently exclude it
    from a selection, and SHOULD count it separately in any confirmation ("9 ready, 3 unchecked").
    Treating "we could not look" as "no" is the defect this endpoint exists to prevent.

    ⛔ This endpoint makes **no outbound calls**. Suitability is served from the last stored probe with
    `checkedAt` beside it, because probing every row of a 500-site page would be an uncached external
    call in an interactive path. `checkedAt: null` means never checked and MUST be shown as such, not as
    a fresh result. Use `probeContentTargets` to refresh.

    ⭐ `requires` takes capability ids a recipe needs; each row then carries `missingCapabilities`, so an
    editor can grey a site out and say what it cannot do. A site whose capabilities are not established
    reports **nothing** missing rather than everything missing — for the same reason `unknown` is not
    `unsuitable`.

    Args:
        org_id (UUID | Unset):
        q (str | Unset):
        suitability (ListContentTargetsSuitability | Unset):
        product_line (str | Unset):
        stack_type (str | Unset):
        group_id (UUID | Unset):
        cms (ListContentTargetsCms | Unset):
        requires (str | Unset):
        limit (int | Unset):  Default: 50.
        offset (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteTargetPage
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
        requires=requires,
        limit=limit,
        offset=offset,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    q: str | Unset = UNSET,
    suitability: ListContentTargetsSuitability | Unset = UNSET,
    product_line: str | Unset = UNSET,
    stack_type: str | Unset = UNSET,
    group_id: UUID | Unset = UNSET,
    cms: ListContentTargetsCms | Unset = UNSET,
    requires: str | Unset = UNSET,
    limit: int | Unset = 50,
    offset: int | Unset = 0,
) -> Response[Error | SiteTargetPage]:
    """Which of your sites can receive a post, and why the rest cannot.

     Every live site in scope with its **suitability**: can it take an article, and — when it cannot —
    whose fact that is. Gated on `links.view`.

    ⛔⛔ `suitability` has five values and the difference between two of them is the whole point of this
    endpoint. `unsuitable` is **measured**: every adapter was asked which sites it claims and each one
    declined, so this kind of site genuinely has nowhere to put an article. `unknown` means **we could
    not determine it** — the box was unreachable, the credential has never been tested, or nothing has
    checked this site yet. A client MUST NOT render `unknown` as a refusal, MUST NOT silently exclude it
    from a selection, and SHOULD count it separately in any confirmation ("9 ready, 3 unchecked").
    Treating "we could not look" as "no" is the defect this endpoint exists to prevent.

    ⛔ This endpoint makes **no outbound calls**. Suitability is served from the last stored probe with
    `checkedAt` beside it, because probing every row of a 500-site page would be an uncached external
    call in an interactive path. `checkedAt: null` means never checked and MUST be shown as such, not as
    a fresh result. Use `probeContentTargets` to refresh.

    ⭐ `requires` takes capability ids a recipe needs; each row then carries `missingCapabilities`, so an
    editor can grey a site out and say what it cannot do. A site whose capabilities are not established
    reports **nothing** missing rather than everything missing — for the same reason `unknown` is not
    `unsuitable`.

    Args:
        org_id (UUID | Unset):
        q (str | Unset):
        suitability (ListContentTargetsSuitability | Unset):
        product_line (str | Unset):
        stack_type (str | Unset):
        group_id (UUID | Unset):
        cms (ListContentTargetsCms | Unset):
        requires (str | Unset):
        limit (int | Unset):  Default: 50.
        offset (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteTargetPage]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        q=q,
        suitability=suitability,
        product_line=product_line,
        stack_type=stack_type,
        group_id=group_id,
        cms=cms,
        requires=requires,
        limit=limit,
        offset=offset,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    q: str | Unset = UNSET,
    suitability: ListContentTargetsSuitability | Unset = UNSET,
    product_line: str | Unset = UNSET,
    stack_type: str | Unset = UNSET,
    group_id: UUID | Unset = UNSET,
    cms: ListContentTargetsCms | Unset = UNSET,
    requires: str | Unset = UNSET,
    limit: int | Unset = 50,
    offset: int | Unset = 0,
) -> Error | SiteTargetPage | None:
    """Which of your sites can receive a post, and why the rest cannot.

     Every live site in scope with its **suitability**: can it take an article, and — when it cannot —
    whose fact that is. Gated on `links.view`.

    ⛔⛔ `suitability` has five values and the difference between two of them is the whole point of this
    endpoint. `unsuitable` is **measured**: every adapter was asked which sites it claims and each one
    declined, so this kind of site genuinely has nowhere to put an article. `unknown` means **we could
    not determine it** — the box was unreachable, the credential has never been tested, or nothing has
    checked this site yet. A client MUST NOT render `unknown` as a refusal, MUST NOT silently exclude it
    from a selection, and SHOULD count it separately in any confirmation ("9 ready, 3 unchecked").
    Treating "we could not look" as "no" is the defect this endpoint exists to prevent.

    ⛔ This endpoint makes **no outbound calls**. Suitability is served from the last stored probe with
    `checkedAt` beside it, because probing every row of a 500-site page would be an uncached external
    call in an interactive path. `checkedAt: null` means never checked and MUST be shown as such, not as
    a fresh result. Use `probeContentTargets` to refresh.

    ⭐ `requires` takes capability ids a recipe needs; each row then carries `missingCapabilities`, so an
    editor can grey a site out and say what it cannot do. A site whose capabilities are not established
    reports **nothing** missing rather than everything missing — for the same reason `unknown` is not
    `unsuitable`.

    Args:
        org_id (UUID | Unset):
        q (str | Unset):
        suitability (ListContentTargetsSuitability | Unset):
        product_line (str | Unset):
        stack_type (str | Unset):
        group_id (UUID | Unset):
        cms (ListContentTargetsCms | Unset):
        requires (str | Unset):
        limit (int | Unset):  Default: 50.
        offset (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteTargetPage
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
            requires=requires,
            limit=limit,
            offset=offset,
        )
    ).parsed
