from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_cdn_header_rules import SiteCdnHeaderRules
from ...models.site_cdn_header_rules_update import SiteCdnHeaderRulesUpdate
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: SiteCdnHeaderRulesUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/sites/{site_id}/cdn/header-rules".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteCdnHeaderRules | None:
    if response.status_code == 200:
        response_200 = SiteCdnHeaderRules.from_dict(response.json())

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
) -> Response[Error | SiteCdnHeaderRules]:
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
    body: SiteCdnHeaderRulesUpdate,
) -> Response[Error | SiteCdnHeaderRules]:
    """Replace a site's own edge response headers.

     **Convergent and whole-list.** The body is the complete ordered list; an empty list removes them
    all. Each rule matches one page path (`exact`) or everything under it (`prefix`) and sets one
    response header to `value`, or removes it when `value` is empty.

    Our managed headers always win: every customer rule runs before ours, and for the same header name
    the later rule's value is the one sent. A name in `protected_headers` or starting `cf-` is a `422`
    (`refusal.edge.headerProtected`; HSTS has its own setting on the certificate card), a malformed name
    or value is a `422` (`refusal.edge.headerNameInvalid`, `refusal.edge.headerValueInvalid`), more
    rules than `max_rules` is a `422` (`refusal.edge.headerRulesTooMany`) and a shared zone is a `422`
    (`refusal.edge.headerRulesSharedZone`). Requires `hosting.cdn.manage`; audited as
    `site.cdn.header_rules_updated`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteCdnHeaderRulesUpdate): The complete ordered list; an empty list removes every
            rule.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteCdnHeaderRules]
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
    body: SiteCdnHeaderRulesUpdate,
) -> Error | SiteCdnHeaderRules | None:
    """Replace a site's own edge response headers.

     **Convergent and whole-list.** The body is the complete ordered list; an empty list removes them
    all. Each rule matches one page path (`exact`) or everything under it (`prefix`) and sets one
    response header to `value`, or removes it when `value` is empty.

    Our managed headers always win: every customer rule runs before ours, and for the same header name
    the later rule's value is the one sent. A name in `protected_headers` or starting `cf-` is a `422`
    (`refusal.edge.headerProtected`; HSTS has its own setting on the certificate card), a malformed name
    or value is a `422` (`refusal.edge.headerNameInvalid`, `refusal.edge.headerValueInvalid`), more
    rules than `max_rules` is a `422` (`refusal.edge.headerRulesTooMany`) and a shared zone is a `422`
    (`refusal.edge.headerRulesSharedZone`). Requires `hosting.cdn.manage`; audited as
    `site.cdn.header_rules_updated`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteCdnHeaderRulesUpdate): The complete ordered list; an empty list removes every
            rule.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteCdnHeaderRules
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
    body: SiteCdnHeaderRulesUpdate,
) -> Response[Error | SiteCdnHeaderRules]:
    """Replace a site's own edge response headers.

     **Convergent and whole-list.** The body is the complete ordered list; an empty list removes them
    all. Each rule matches one page path (`exact`) or everything under it (`prefix`) and sets one
    response header to `value`, or removes it when `value` is empty.

    Our managed headers always win: every customer rule runs before ours, and for the same header name
    the later rule's value is the one sent. A name in `protected_headers` or starting `cf-` is a `422`
    (`refusal.edge.headerProtected`; HSTS has its own setting on the certificate card), a malformed name
    or value is a `422` (`refusal.edge.headerNameInvalid`, `refusal.edge.headerValueInvalid`), more
    rules than `max_rules` is a `422` (`refusal.edge.headerRulesTooMany`) and a shared zone is a `422`
    (`refusal.edge.headerRulesSharedZone`). Requires `hosting.cdn.manage`; audited as
    `site.cdn.header_rules_updated`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteCdnHeaderRulesUpdate): The complete ordered list; an empty list removes every
            rule.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteCdnHeaderRules]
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
    body: SiteCdnHeaderRulesUpdate,
) -> Error | SiteCdnHeaderRules | None:
    """Replace a site's own edge response headers.

     **Convergent and whole-list.** The body is the complete ordered list; an empty list removes them
    all. Each rule matches one page path (`exact`) or everything under it (`prefix`) and sets one
    response header to `value`, or removes it when `value` is empty.

    Our managed headers always win: every customer rule runs before ours, and for the same header name
    the later rule's value is the one sent. A name in `protected_headers` or starting `cf-` is a `422`
    (`refusal.edge.headerProtected`; HSTS has its own setting on the certificate card), a malformed name
    or value is a `422` (`refusal.edge.headerNameInvalid`, `refusal.edge.headerValueInvalid`), more
    rules than `max_rules` is a `422` (`refusal.edge.headerRulesTooMany`) and a shared zone is a `422`
    (`refusal.edge.headerRulesSharedZone`). Requires `hosting.cdn.manage`; audited as
    `site.cdn.header_rules_updated`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteCdnHeaderRulesUpdate): The complete ordered list; an empty list removes every
            rule.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteCdnHeaderRules
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
