from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.visibility_audit_kind import VisibilityAuditKind
from ...models.visibility_sample import VisibilitySample
from ...types import Response


def _get_kwargs(
    kind: VisibilityAuditKind,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/visibility/samples/{kind}".format(
            kind=quote(str(kind), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | VisibilitySample | None:
    if response.status_code == 200:
        response_200 = VisibilitySample.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | VisibilitySample]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    kind: VisibilityAuditKind,
    *,
    client: AuthenticatedClient,
) -> Response[Error | VisibilitySample]:
    """The published sample reading a locked visibility tool shows.

     A real result of one tool, taken from one of Zinn Digital®'s OWN sites and published by staff, so a
    customer who does not hold the tool can see what it returns before buying it. Every caller sees the
    same copy: it is catalogue data, read from a published table, and no organisation's audit is read to
    answer this call. Fields that are ours to know (what a run cost us, allowance use) are not in the
    copy. `404` when no sample has been published for this tool, or the tool does not draw from an
    audit.

    Args:
        kind (VisibilityAuditKind): Which product an audit belongs to. `ai_visibility` — do the
            answer engines cite this site, and is it fit to be cited at all. `reputation` — ratings
            and recent reviews across Google, Trustpilot and Tripadvisor. `onpage` — a whole-site
            technical crawl. `product_data` — who else is selling this customer's products on Google
            Shopping and Amazon, where they come on the shelf, and how their price compares to the
            cheapest seller. `rank` — where this domain sits in the organic results for phrases the
            customer chose, in the market they sell in, checked daily. `backlinks` — the live link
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
        Response[Error | VisibilitySample]
    """

    kwargs = _get_kwargs(
        kind=kind,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    kind: VisibilityAuditKind,
    *,
    client: AuthenticatedClient,
) -> Error | VisibilitySample | None:
    """The published sample reading a locked visibility tool shows.

     A real result of one tool, taken from one of Zinn Digital®'s OWN sites and published by staff, so a
    customer who does not hold the tool can see what it returns before buying it. Every caller sees the
    same copy: it is catalogue data, read from a published table, and no organisation's audit is read to
    answer this call. Fields that are ours to know (what a run cost us, allowance use) are not in the
    copy. `404` when no sample has been published for this tool, or the tool does not draw from an
    audit.

    Args:
        kind (VisibilityAuditKind): Which product an audit belongs to. `ai_visibility` — do the
            answer engines cite this site, and is it fit to be cited at all. `reputation` — ratings
            and recent reviews across Google, Trustpilot and Tripadvisor. `onpage` — a whole-site
            technical crawl. `product_data` — who else is selling this customer's products on Google
            Shopping and Amazon, where they come on the shelf, and how their price compares to the
            cheapest seller. `rank` — where this domain sits in the organic results for phrases the
            customer chose, in the market they sell in, checked daily. `backlinks` — the live link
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
        Error | VisibilitySample
    """

    return sync_detailed(
        kind=kind,
        client=client,
    ).parsed


async def asyncio_detailed(
    kind: VisibilityAuditKind,
    *,
    client: AuthenticatedClient,
) -> Response[Error | VisibilitySample]:
    """The published sample reading a locked visibility tool shows.

     A real result of one tool, taken from one of Zinn Digital®'s OWN sites and published by staff, so a
    customer who does not hold the tool can see what it returns before buying it. Every caller sees the
    same copy: it is catalogue data, read from a published table, and no organisation's audit is read to
    answer this call. Fields that are ours to know (what a run cost us, allowance use) are not in the
    copy. `404` when no sample has been published for this tool, or the tool does not draw from an
    audit.

    Args:
        kind (VisibilityAuditKind): Which product an audit belongs to. `ai_visibility` — do the
            answer engines cite this site, and is it fit to be cited at all. `reputation` — ratings
            and recent reviews across Google, Trustpilot and Tripadvisor. `onpage` — a whole-site
            technical crawl. `product_data` — who else is selling this customer's products on Google
            Shopping and Amazon, where they come on the shelf, and how their price compares to the
            cheapest seller. `rank` — where this domain sits in the organic results for phrases the
            customer chose, in the market they sell in, checked daily. `backlinks` — the live link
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
        Response[Error | VisibilitySample]
    """

    kwargs = _get_kwargs(
        kind=kind,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    kind: VisibilityAuditKind,
    *,
    client: AuthenticatedClient,
) -> Error | VisibilitySample | None:
    """The published sample reading a locked visibility tool shows.

     A real result of one tool, taken from one of Zinn Digital®'s OWN sites and published by staff, so a
    customer who does not hold the tool can see what it returns before buying it. Every caller sees the
    same copy: it is catalogue data, read from a published table, and no organisation's audit is read to
    answer this call. Fields that are ours to know (what a run cost us, allowance use) are not in the
    copy. `404` when no sample has been published for this tool, or the tool does not draw from an
    audit.

    Args:
        kind (VisibilityAuditKind): Which product an audit belongs to. `ai_visibility` — do the
            answer engines cite this site, and is it fit to be cited at all. `reputation` — ratings
            and recent reviews across Google, Trustpilot and Tripadvisor. `onpage` — a whole-site
            technical crawl. `product_data` — who else is selling this customer's products on Google
            Shopping and Amazon, where they come on the shelf, and how their price compares to the
            cheapest seller. `rank` — where this domain sits in the organic results for phrases the
            customer chose, in the market they sell in, checked daily. `backlinks` — the live link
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
        Error | VisibilitySample
    """

    return (
        await asyncio_detailed(
            kind=kind,
            client=client,
        )
    ).parsed
