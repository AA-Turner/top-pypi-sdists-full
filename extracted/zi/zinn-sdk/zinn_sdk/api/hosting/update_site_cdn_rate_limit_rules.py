from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_cdn_rate_limit_rules import SiteCdnRateLimitRules
from ...models.site_cdn_rate_limit_rules_update import SiteCdnRateLimitRulesUpdate
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: SiteCdnRateLimitRulesUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/sites/{site_id}/cdn/rate-limit-rules".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteCdnRateLimitRules | None:
    if response.status_code == 200:
        response_200 = SiteCdnRateLimitRules.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if response.status_code == 502:
        response_502 = Error.from_dict(response.json())

        return response_502

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteCdnRateLimitRules]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteCdnRateLimitRulesUpdate,
) -> Response[Error | SiteCdnRateLimitRules]:
    """Replace a site's edge rate-limit rules.

     The whole list: rules not in it are removed, an empty list removes every rule of this site. Rules
    that are not this site's are never touched. A list the plan does not allow (too many rules, a
    period, block time or action outside `limits`) is refused with `422`
    (`refusal.edge.rateLimitTooManyRules`, `refusal.edge.rateLimitRuleNotOnPlan`) before anything is
    written. `path` accepts letters, digits and `. _ ~ - /` only; the `login` rule matches one page
    exactly. A site on a shared preview zone is refused with `422`. Audited as
    `site.cdn.rate_limit_rules_updated`. Requires `hosting.cdn.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteCdnRateLimitRulesUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteCdnRateLimitRules]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteCdnRateLimitRulesUpdate,
) -> Error | SiteCdnRateLimitRules | None:
    """Replace a site's edge rate-limit rules.

     The whole list: rules not in it are removed, an empty list removes every rule of this site. Rules
    that are not this site's are never touched. A list the plan does not allow (too many rules, a
    period, block time or action outside `limits`) is refused with `422`
    (`refusal.edge.rateLimitTooManyRules`, `refusal.edge.rateLimitRuleNotOnPlan`) before anything is
    written. `path` accepts letters, digits and `. _ ~ - /` only; the `login` rule matches one page
    exactly. A site on a shared preview zone is refused with `422`. Audited as
    `site.cdn.rate_limit_rules_updated`. Requires `hosting.cdn.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteCdnRateLimitRulesUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteCdnRateLimitRules
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteCdnRateLimitRulesUpdate,
) -> Response[Error | SiteCdnRateLimitRules]:
    """Replace a site's edge rate-limit rules.

     The whole list: rules not in it are removed, an empty list removes every rule of this site. Rules
    that are not this site's are never touched. A list the plan does not allow (too many rules, a
    period, block time or action outside `limits`) is refused with `422`
    (`refusal.edge.rateLimitTooManyRules`, `refusal.edge.rateLimitRuleNotOnPlan`) before anything is
    written. `path` accepts letters, digits and `. _ ~ - /` only; the `login` rule matches one page
    exactly. A site on a shared preview zone is refused with `422`. Audited as
    `site.cdn.rate_limit_rules_updated`. Requires `hosting.cdn.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteCdnRateLimitRulesUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteCdnRateLimitRules]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteCdnRateLimitRulesUpdate,
) -> Error | SiteCdnRateLimitRules | None:
    """Replace a site's edge rate-limit rules.

     The whole list: rules not in it are removed, an empty list removes every rule of this site. Rules
    that are not this site's are never touched. A list the plan does not allow (too many rules, a
    period, block time or action outside `limits`) is refused with `422`
    (`refusal.edge.rateLimitTooManyRules`, `refusal.edge.rateLimitRuleNotOnPlan`) before anything is
    written. `path` accepts letters, digits and `. _ ~ - /` only; the `login` rule matches one page
    exactly. A site on a shared preview zone is refused with `422`. Audited as
    `site.cdn.rate_limit_rules_updated`. Requires `hosting.cdn.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteCdnRateLimitRulesUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteCdnRateLimitRules
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
