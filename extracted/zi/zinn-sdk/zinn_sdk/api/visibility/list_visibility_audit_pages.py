from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_visibility_audit_pages_response_200 import ListVisibilityAuditPagesResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    audit_id: UUID,
    *,
    issue: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["issue"] = issue

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/visibility/audits/{audit_id}/pages".format(
            audit_id=quote(str(audit_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListVisibilityAuditPagesResponse200 | None:
    if response.status_code == 200:
        response_200 = ListVisibilityAuditPagesResponse200.from_dict(response.json())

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
) -> Response[Error | ListVisibilityAuditPagesResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    audit_id: UUID,
    *,
    client: AuthenticatedClient,
    issue: str | Unset = UNSET,
) -> Response[Error | ListVisibilityAuditPagesResponse200]:
    """Every affected page of a site audit, with its faults.

     P5-057. A site audit (`kind=onpage`) counts each fault; this lists WHICH pages carry it: every
    crawled URL with at least one fault, its HTTP status, its fault codes (the same codes as the audit's
    findings), the broken link targets on it and, for a page that cannot be indexed, why. Complete,
    never a sample: the audit's crawl budget bounds it, plus the non-indexable URLs the crawler found.
    Read from the crawl the audit already paid for, so it spends nothing. `issue_counts` counts pages
    per code over the whole list before `issue` filters it. Refused with `422`
    (`refusal.visibility.onpagePagesUnavailable`) when the crawl's pages can no longer be read: run the
    audit again.

    Args:
        audit_id (UUID):
        issue (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListVisibilityAuditPagesResponse200]
    """

    kwargs = _get_kwargs(
        audit_id=audit_id,
        issue=issue,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    audit_id: UUID,
    *,
    client: AuthenticatedClient,
    issue: str | Unset = UNSET,
) -> Error | ListVisibilityAuditPagesResponse200 | None:
    """Every affected page of a site audit, with its faults.

     P5-057. A site audit (`kind=onpage`) counts each fault; this lists WHICH pages carry it: every
    crawled URL with at least one fault, its HTTP status, its fault codes (the same codes as the audit's
    findings), the broken link targets on it and, for a page that cannot be indexed, why. Complete,
    never a sample: the audit's crawl budget bounds it, plus the non-indexable URLs the crawler found.
    Read from the crawl the audit already paid for, so it spends nothing. `issue_counts` counts pages
    per code over the whole list before `issue` filters it. Refused with `422`
    (`refusal.visibility.onpagePagesUnavailable`) when the crawl's pages can no longer be read: run the
    audit again.

    Args:
        audit_id (UUID):
        issue (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListVisibilityAuditPagesResponse200
    """

    return sync_detailed(
        audit_id=audit_id,
        client=client,
        issue=issue,
    ).parsed


async def asyncio_detailed(
    audit_id: UUID,
    *,
    client: AuthenticatedClient,
    issue: str | Unset = UNSET,
) -> Response[Error | ListVisibilityAuditPagesResponse200]:
    """Every affected page of a site audit, with its faults.

     P5-057. A site audit (`kind=onpage`) counts each fault; this lists WHICH pages carry it: every
    crawled URL with at least one fault, its HTTP status, its fault codes (the same codes as the audit's
    findings), the broken link targets on it and, for a page that cannot be indexed, why. Complete,
    never a sample: the audit's crawl budget bounds it, plus the non-indexable URLs the crawler found.
    Read from the crawl the audit already paid for, so it spends nothing. `issue_counts` counts pages
    per code over the whole list before `issue` filters it. Refused with `422`
    (`refusal.visibility.onpagePagesUnavailable`) when the crawl's pages can no longer be read: run the
    audit again.

    Args:
        audit_id (UUID):
        issue (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListVisibilityAuditPagesResponse200]
    """

    kwargs = _get_kwargs(
        audit_id=audit_id,
        issue=issue,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    audit_id: UUID,
    *,
    client: AuthenticatedClient,
    issue: str | Unset = UNSET,
) -> Error | ListVisibilityAuditPagesResponse200 | None:
    """Every affected page of a site audit, with its faults.

     P5-057. A site audit (`kind=onpage`) counts each fault; this lists WHICH pages carry it: every
    crawled URL with at least one fault, its HTTP status, its fault codes (the same codes as the audit's
    findings), the broken link targets on it and, for a page that cannot be indexed, why. Complete,
    never a sample: the audit's crawl budget bounds it, plus the non-indexable URLs the crawler found.
    Read from the crawl the audit already paid for, so it spends nothing. `issue_counts` counts pages
    per code over the whole list before `issue` filters it. Refused with `422`
    (`refusal.visibility.onpagePagesUnavailable`) when the crawl's pages can no longer be read: run the
    audit again.

    Args:
        audit_id (UUID):
        issue (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListVisibilityAuditPagesResponse200
    """

    return (
        await asyncio_detailed(
            audit_id=audit_id,
            client=client,
            issue=issue,
        )
    ).parsed
