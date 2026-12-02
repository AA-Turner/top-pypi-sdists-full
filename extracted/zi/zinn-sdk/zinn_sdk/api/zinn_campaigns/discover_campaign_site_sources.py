from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.discover_campaign_site_sources_body import DiscoverCampaignSiteSourcesBody
from ...models.discover_campaign_site_sources_response_200 import DiscoverCampaignSiteSourcesResponse200
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: DiscoverCampaignSiteSourcesBody,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/email-marketing/site-sources/discover",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> DiscoverCampaignSiteSourcesResponse200 | Error | None:
    if response.status_code == 200:
        response_200 = DiscoverCampaignSiteSourcesResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 402:
        response_402 = Error.from_dict(response.json())

        return response_402

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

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
) -> Response[DiscoverCampaignSiteSourcesResponse200 | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: DiscoverCampaignSiteSourcesBody,
    org_id: UUID | Unset = UNSET,
) -> Response[DiscoverCampaignSiteSourcesResponse200 | Error]:
    """Rank a hosted site's tables as contact sources, with optional Ask AI.

     Gated on `email_marketing.manage`. Reads the site's schema only (no rows). With `ai: true` the
    tables are also ranked by Zinn® AI, metered as `campaigns_site_ai` against the organisation's AI
    allowance and audit-logged (`email_marketing.site_source.ai_ranked`).

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (DiscoverCampaignSiteSourcesBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DiscoverCampaignSiteSourcesResponse200 | Error]
    """

    kwargs = _get_kwargs(
        body=body,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: DiscoverCampaignSiteSourcesBody,
    org_id: UUID | Unset = UNSET,
) -> DiscoverCampaignSiteSourcesResponse200 | Error | None:
    """Rank a hosted site's tables as contact sources, with optional Ask AI.

     Gated on `email_marketing.manage`. Reads the site's schema only (no rows). With `ai: true` the
    tables are also ranked by Zinn® AI, metered as `campaigns_site_ai` against the organisation's AI
    allowance and audit-logged (`email_marketing.site_source.ai_ranked`).

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (DiscoverCampaignSiteSourcesBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DiscoverCampaignSiteSourcesResponse200 | Error
    """

    return sync_detailed(
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: DiscoverCampaignSiteSourcesBody,
    org_id: UUID | Unset = UNSET,
) -> Response[DiscoverCampaignSiteSourcesResponse200 | Error]:
    """Rank a hosted site's tables as contact sources, with optional Ask AI.

     Gated on `email_marketing.manage`. Reads the site's schema only (no rows). With `ai: true` the
    tables are also ranked by Zinn® AI, metered as `campaigns_site_ai` against the organisation's AI
    allowance and audit-logged (`email_marketing.site_source.ai_ranked`).

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (DiscoverCampaignSiteSourcesBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DiscoverCampaignSiteSourcesResponse200 | Error]
    """

    kwargs = _get_kwargs(
        body=body,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: DiscoverCampaignSiteSourcesBody,
    org_id: UUID | Unset = UNSET,
) -> DiscoverCampaignSiteSourcesResponse200 | Error | None:
    """Rank a hosted site's tables as contact sources, with optional Ask AI.

     Gated on `email_marketing.manage`. Reads the site's schema only (no rows). With `ai: true` the
    tables are also ranked by Zinn® AI, metered as `campaigns_site_ai` against the organisation's AI
    allowance and audit-logged (`email_marketing.site_source.ai_ranked`).

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (DiscoverCampaignSiteSourcesBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DiscoverCampaignSiteSourcesResponse200 | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
