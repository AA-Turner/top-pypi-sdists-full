from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.visibility_audit_kind import VisibilityAuditKind
from ...models.visibility_audit_list import VisibilityAuditList
from ...types import UNSET, Response, Unset


def _get_kwargs(
    target_id: UUID,
    *,
    kind: VisibilityAuditKind | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_kind: str | Unset = UNSET
    if not isinstance(kind, Unset):
        json_kind = kind.value

    params["kind"] = json_kind

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/visibility/targets/{target_id}/audits".format(
            target_id=quote(str(target_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | VisibilityAuditList | None:
    if response.status_code == 200:
        response_200 = VisibilityAuditList.from_dict(response.json())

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

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | VisibilityAuditList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    target_id: UUID,
    *,
    client: AuthenticatedClient,
    kind: VisibilityAuditKind | Unset = UNSET,
) -> Response[Error | VisibilityAuditList]:
    """A watched domain's audit history.

     Recent audits for one product, newest first, bounded server-side. **The trend is the product** —
    "three engines recommended you in July and one does now" — and a single current reading cannot
    express it.

    The **newest** audit carries its `findings` (the same list `getVisibilityAudit` returns), so one
    call draws the latest result with every check; older audits omit them.

    This never calls a provider, so it is free to render and poll.

    Args:
        target_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        kind (VisibilityAuditKind | Unset): Which product an audit belongs to. `ai_visibility` —
            do the answer engines cite this site, and is it fit to be cited at all. `reputation` —
            ratings and recent reviews across Google, Trustpilot and Tripadvisor. `onpage` — a whole-
            site technical crawl. `product_data` — who else is selling this customer's products on
            Google Shopping and Amazon, where they come on the shelf, and how their price compares to
            the cheapest seller. `rank` — where this domain sits in the organic results for phrases
            the customer chose, in the market they sell in, checked daily. `backlinks` — the live link
            profile and what has been gained and lost since the last reading. `keyword_research` —
            which search phrases are worth targeting, how many people search them each month, how hard
            the first page is to break into, and what advertisers pay for a click; each idea in
            `summary.ideas` also carries `difficulty_type` (easy 0-39, medium 40-69, hard 70+; null
            without a score; DAY-0506), `competition` (0-100), `intent` (the vendor's main search
            intent, or null) and `monthly_searches` (12 months, oldest first; empty on a run stored
            before 2026-11-28); an idea the related-searches add-on found (P5-058, `related` on
            `runVisibilityAudit`) also carries `source: related`. `competitors` — which sites compete
            with this domain in the organic results, how much they overlap, and the phrases they win
            that this domain does not. `domain_score` — what a domain is measurably worth in search:
            its organic traffic, how many phrases it ranks for, and what that traffic would cost to
            buy as advertising. `link_watch` — the individual links the customer watches, each page
            opened by our own fetcher and checked for the link still being there, still followed and
            still carrying its anchor. Part of Backlink Monitoring, never sold on its own, and never
            charged: no vendor is called. `brand_mentions` — which public web pages mention the
            phrases the customer listens for (a brand, a product, a person), in what tone, and how
            that count moves; each phrase is checked on its own schedule. `local_rank` — where a
            business sits on Google Maps, in the local 3-pack on the results page and in the organic
            results, for chosen keywords searched from chosen towns; each keyword in each town is one
            check of the plan's monthly allowance, never a credit charge. `brand_serp` — brand page 1:
            what Google's first page shows for the customer's brand and up to four variants, each new
            result read for tone, with an alert on a NEW negative one; sold only per check from Zinn®
            credits (`funding: credits`).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | VisibilityAuditList]
    """

    kwargs = _get_kwargs(
        target_id=target_id,
        kind=kind,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    target_id: UUID,
    *,
    client: AuthenticatedClient,
    kind: VisibilityAuditKind | Unset = UNSET,
) -> Error | VisibilityAuditList | None:
    """A watched domain's audit history.

     Recent audits for one product, newest first, bounded server-side. **The trend is the product** —
    "three engines recommended you in July and one does now" — and a single current reading cannot
    express it.

    The **newest** audit carries its `findings` (the same list `getVisibilityAudit` returns), so one
    call draws the latest result with every check; older audits omit them.

    This never calls a provider, so it is free to render and poll.

    Args:
        target_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        kind (VisibilityAuditKind | Unset): Which product an audit belongs to. `ai_visibility` —
            do the answer engines cite this site, and is it fit to be cited at all. `reputation` —
            ratings and recent reviews across Google, Trustpilot and Tripadvisor. `onpage` — a whole-
            site technical crawl. `product_data` — who else is selling this customer's products on
            Google Shopping and Amazon, where they come on the shelf, and how their price compares to
            the cheapest seller. `rank` — where this domain sits in the organic results for phrases
            the customer chose, in the market they sell in, checked daily. `backlinks` — the live link
            profile and what has been gained and lost since the last reading. `keyword_research` —
            which search phrases are worth targeting, how many people search them each month, how hard
            the first page is to break into, and what advertisers pay for a click; each idea in
            `summary.ideas` also carries `difficulty_type` (easy 0-39, medium 40-69, hard 70+; null
            without a score; DAY-0506), `competition` (0-100), `intent` (the vendor's main search
            intent, or null) and `monthly_searches` (12 months, oldest first; empty on a run stored
            before 2026-11-28); an idea the related-searches add-on found (P5-058, `related` on
            `runVisibilityAudit`) also carries `source: related`. `competitors` — which sites compete
            with this domain in the organic results, how much they overlap, and the phrases they win
            that this domain does not. `domain_score` — what a domain is measurably worth in search:
            its organic traffic, how many phrases it ranks for, and what that traffic would cost to
            buy as advertising. `link_watch` — the individual links the customer watches, each page
            opened by our own fetcher and checked for the link still being there, still followed and
            still carrying its anchor. Part of Backlink Monitoring, never sold on its own, and never
            charged: no vendor is called. `brand_mentions` — which public web pages mention the
            phrases the customer listens for (a brand, a product, a person), in what tone, and how
            that count moves; each phrase is checked on its own schedule. `local_rank` — where a
            business sits on Google Maps, in the local 3-pack on the results page and in the organic
            results, for chosen keywords searched from chosen towns; each keyword in each town is one
            check of the plan's monthly allowance, never a credit charge. `brand_serp` — brand page 1:
            what Google's first page shows for the customer's brand and up to four variants, each new
            result read for tone, with an alert on a NEW negative one; sold only per check from Zinn®
            credits (`funding: credits`).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | VisibilityAuditList
    """

    return sync_detailed(
        target_id=target_id,
        client=client,
        kind=kind,
    ).parsed


async def asyncio_detailed(
    target_id: UUID,
    *,
    client: AuthenticatedClient,
    kind: VisibilityAuditKind | Unset = UNSET,
) -> Response[Error | VisibilityAuditList]:
    """A watched domain's audit history.

     Recent audits for one product, newest first, bounded server-side. **The trend is the product** —
    "three engines recommended you in July and one does now" — and a single current reading cannot
    express it.

    The **newest** audit carries its `findings` (the same list `getVisibilityAudit` returns), so one
    call draws the latest result with every check; older audits omit them.

    This never calls a provider, so it is free to render and poll.

    Args:
        target_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        kind (VisibilityAuditKind | Unset): Which product an audit belongs to. `ai_visibility` —
            do the answer engines cite this site, and is it fit to be cited at all. `reputation` —
            ratings and recent reviews across Google, Trustpilot and Tripadvisor. `onpage` — a whole-
            site technical crawl. `product_data` — who else is selling this customer's products on
            Google Shopping and Amazon, where they come on the shelf, and how their price compares to
            the cheapest seller. `rank` — where this domain sits in the organic results for phrases
            the customer chose, in the market they sell in, checked daily. `backlinks` — the live link
            profile and what has been gained and lost since the last reading. `keyword_research` —
            which search phrases are worth targeting, how many people search them each month, how hard
            the first page is to break into, and what advertisers pay for a click; each idea in
            `summary.ideas` also carries `difficulty_type` (easy 0-39, medium 40-69, hard 70+; null
            without a score; DAY-0506), `competition` (0-100), `intent` (the vendor's main search
            intent, or null) and `monthly_searches` (12 months, oldest first; empty on a run stored
            before 2026-11-28); an idea the related-searches add-on found (P5-058, `related` on
            `runVisibilityAudit`) also carries `source: related`. `competitors` — which sites compete
            with this domain in the organic results, how much they overlap, and the phrases they win
            that this domain does not. `domain_score` — what a domain is measurably worth in search:
            its organic traffic, how many phrases it ranks for, and what that traffic would cost to
            buy as advertising. `link_watch` — the individual links the customer watches, each page
            opened by our own fetcher and checked for the link still being there, still followed and
            still carrying its anchor. Part of Backlink Monitoring, never sold on its own, and never
            charged: no vendor is called. `brand_mentions` — which public web pages mention the
            phrases the customer listens for (a brand, a product, a person), in what tone, and how
            that count moves; each phrase is checked on its own schedule. `local_rank` — where a
            business sits on Google Maps, in the local 3-pack on the results page and in the organic
            results, for chosen keywords searched from chosen towns; each keyword in each town is one
            check of the plan's monthly allowance, never a credit charge. `brand_serp` — brand page 1:
            what Google's first page shows for the customer's brand and up to four variants, each new
            result read for tone, with an alert on a NEW negative one; sold only per check from Zinn®
            credits (`funding: credits`).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | VisibilityAuditList]
    """

    kwargs = _get_kwargs(
        target_id=target_id,
        kind=kind,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    target_id: UUID,
    *,
    client: AuthenticatedClient,
    kind: VisibilityAuditKind | Unset = UNSET,
) -> Error | VisibilityAuditList | None:
    """A watched domain's audit history.

     Recent audits for one product, newest first, bounded server-side. **The trend is the product** —
    "three engines recommended you in July and one does now" — and a single current reading cannot
    express it.

    The **newest** audit carries its `findings` (the same list `getVisibilityAudit` returns), so one
    call draws the latest result with every check; older audits omit them.

    This never calls a provider, so it is free to render and poll.

    Args:
        target_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        kind (VisibilityAuditKind | Unset): Which product an audit belongs to. `ai_visibility` —
            do the answer engines cite this site, and is it fit to be cited at all. `reputation` —
            ratings and recent reviews across Google, Trustpilot and Tripadvisor. `onpage` — a whole-
            site technical crawl. `product_data` — who else is selling this customer's products on
            Google Shopping and Amazon, where they come on the shelf, and how their price compares to
            the cheapest seller. `rank` — where this domain sits in the organic results for phrases
            the customer chose, in the market they sell in, checked daily. `backlinks` — the live link
            profile and what has been gained and lost since the last reading. `keyword_research` —
            which search phrases are worth targeting, how many people search them each month, how hard
            the first page is to break into, and what advertisers pay for a click; each idea in
            `summary.ideas` also carries `difficulty_type` (easy 0-39, medium 40-69, hard 70+; null
            without a score; DAY-0506), `competition` (0-100), `intent` (the vendor's main search
            intent, or null) and `monthly_searches` (12 months, oldest first; empty on a run stored
            before 2026-11-28); an idea the related-searches add-on found (P5-058, `related` on
            `runVisibilityAudit`) also carries `source: related`. `competitors` — which sites compete
            with this domain in the organic results, how much they overlap, and the phrases they win
            that this domain does not. `domain_score` — what a domain is measurably worth in search:
            its organic traffic, how many phrases it ranks for, and what that traffic would cost to
            buy as advertising. `link_watch` — the individual links the customer watches, each page
            opened by our own fetcher and checked for the link still being there, still followed and
            still carrying its anchor. Part of Backlink Monitoring, never sold on its own, and never
            charged: no vendor is called. `brand_mentions` — which public web pages mention the
            phrases the customer listens for (a brand, a product, a person), in what tone, and how
            that count moves; each phrase is checked on its own schedule. `local_rank` — where a
            business sits on Google Maps, in the local 3-pack on the results page and in the organic
            results, for chosen keywords searched from chosen towns; each keyword in each town is one
            check of the plan's monthly allowance, never a credit charge. `brand_serp` — brand page 1:
            what Google's first page shows for the customer's brand and up to four variants, each new
            result read for tone, with an alert on a NEW negative one; sold only per check from Zinn®
            credits (`funding: credits`).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | VisibilityAuditList
    """

    return (
        await asyncio_detailed(
            target_id=target_id,
            client=client,
            kind=kind,
        )
    ).parsed
