from http import HTTPStatus
from typing import Any, cast

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.post_lead_store_share_domains_body import PostLeadStoreShareDomainsBody
from ...models.post_lead_store_share_domains_project import PostLeadStoreShareDomainsProject
from ...models.post_lead_store_share_domains_response_200 import PostLeadStoreShareDomainsResponse200
from ...types import UNSET, Response


def _get_kwargs(
    *,
    body: PostLeadStoreShareDomainsBody,
    project: PostLeadStoreShareDomainsProject,
    x_share_timestamp: str,
    x_share_signature: str,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    headers["X-Share-Timestamp"] = str(x_share_timestamp)

    headers["X-Share-Signature"] = str(x_share_signature)

    params: dict[str, Any] = {}

    json_project = project.value
    params["project"] = json_project

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/leadstore/share/domains",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | PostLeadStoreShareDomainsResponse200 | None:
    if response.status_code == 200:
        response_200 = PostLeadStoreShareDomainsResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = cast(Any, None)
        return response_400

    if response.status_code == 401:
        response_401 = cast(Any, None)
        return response_401

    if response.status_code == 404:
        response_404 = cast(Any, None)
        return response_404

    if response.status_code == 413:
        response_413 = cast(Any, None)
        return response_413

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Any | PostLeadStoreShareDomainsResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PostLeadStoreShareDomainsBody,
    project: PostLeadStoreShareDomainsProject,
    x_share_timestamp: str,
    x_share_signature: str,
) -> Response[Any | PostLeadStoreShareDomainsResponse200]:
    """A sister project reads and writes the shared site checks and classifier results before and after
    checking a domain.

     **Unauthenticated by design**, signed exactly like `/v1/leadstore/share/verdicts` (LEADDEDUP
    2026-12-08, owner order: a lead or domain is checked ONCE across V2, Zinn Hub® and LAUNCH). `lookup`
    answers every domain some project checked in the last 90 days (a reported check, or V2's own tech
    scan of a held company, `project: v2`); `report` writes a check back (newest wins) and marks a held
    company scanned so V2 never re-fetches it. Domains are reduced to the registrable domain
    (`https://www.shop.example.co.uk/x` -> `example.co.uk`). The report is applied BEFORE the lookup. At
    most 5000 per list.

    Args:
        project (PostLeadStoreShareDomainsProject):
        x_share_timestamp (str):
        x_share_signature (str):
        body (PostLeadStoreShareDomainsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | PostLeadStoreShareDomainsResponse200]
    """

    kwargs = _get_kwargs(
        body=body,
        project=project,
        x_share_timestamp=x_share_timestamp,
        x_share_signature=x_share_signature,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: PostLeadStoreShareDomainsBody,
    project: PostLeadStoreShareDomainsProject,
    x_share_timestamp: str,
    x_share_signature: str,
) -> Any | PostLeadStoreShareDomainsResponse200 | None:
    """A sister project reads and writes the shared site checks and classifier results before and after
    checking a domain.

     **Unauthenticated by design**, signed exactly like `/v1/leadstore/share/verdicts` (LEADDEDUP
    2026-12-08, owner order: a lead or domain is checked ONCE across V2, Zinn Hub® and LAUNCH). `lookup`
    answers every domain some project checked in the last 90 days (a reported check, or V2's own tech
    scan of a held company, `project: v2`); `report` writes a check back (newest wins) and marks a held
    company scanned so V2 never re-fetches it. Domains are reduced to the registrable domain
    (`https://www.shop.example.co.uk/x` -> `example.co.uk`). The report is applied BEFORE the lookup. At
    most 5000 per list.

    Args:
        project (PostLeadStoreShareDomainsProject):
        x_share_timestamp (str):
        x_share_signature (str):
        body (PostLeadStoreShareDomainsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | PostLeadStoreShareDomainsResponse200
    """

    return sync_detailed(
        client=client,
        body=body,
        project=project,
        x_share_timestamp=x_share_timestamp,
        x_share_signature=x_share_signature,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PostLeadStoreShareDomainsBody,
    project: PostLeadStoreShareDomainsProject,
    x_share_timestamp: str,
    x_share_signature: str,
) -> Response[Any | PostLeadStoreShareDomainsResponse200]:
    """A sister project reads and writes the shared site checks and classifier results before and after
    checking a domain.

     **Unauthenticated by design**, signed exactly like `/v1/leadstore/share/verdicts` (LEADDEDUP
    2026-12-08, owner order: a lead or domain is checked ONCE across V2, Zinn Hub® and LAUNCH). `lookup`
    answers every domain some project checked in the last 90 days (a reported check, or V2's own tech
    scan of a held company, `project: v2`); `report` writes a check back (newest wins) and marks a held
    company scanned so V2 never re-fetches it. Domains are reduced to the registrable domain
    (`https://www.shop.example.co.uk/x` -> `example.co.uk`). The report is applied BEFORE the lookup. At
    most 5000 per list.

    Args:
        project (PostLeadStoreShareDomainsProject):
        x_share_timestamp (str):
        x_share_signature (str):
        body (PostLeadStoreShareDomainsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | PostLeadStoreShareDomainsResponse200]
    """

    kwargs = _get_kwargs(
        body=body,
        project=project,
        x_share_timestamp=x_share_timestamp,
        x_share_signature=x_share_signature,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: PostLeadStoreShareDomainsBody,
    project: PostLeadStoreShareDomainsProject,
    x_share_timestamp: str,
    x_share_signature: str,
) -> Any | PostLeadStoreShareDomainsResponse200 | None:
    """A sister project reads and writes the shared site checks and classifier results before and after
    checking a domain.

     **Unauthenticated by design**, signed exactly like `/v1/leadstore/share/verdicts` (LEADDEDUP
    2026-12-08, owner order: a lead or domain is checked ONCE across V2, Zinn Hub® and LAUNCH). `lookup`
    answers every domain some project checked in the last 90 days (a reported check, or V2's own tech
    scan of a held company, `project: v2`); `report` writes a check back (newest wins) and marks a held
    company scanned so V2 never re-fetches it. Domains are reduced to the registrable domain
    (`https://www.shop.example.co.uk/x` -> `example.co.uk`). The report is applied BEFORE the lookup. At
    most 5000 per list.

    Args:
        project (PostLeadStoreShareDomainsProject):
        x_share_timestamp (str):
        x_share_signature (str):
        body (PostLeadStoreShareDomainsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | PostLeadStoreShareDomainsResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            project=project,
            x_share_timestamp=x_share_timestamp,
            x_share_signature=x_share_signature,
        )
    ).parsed
