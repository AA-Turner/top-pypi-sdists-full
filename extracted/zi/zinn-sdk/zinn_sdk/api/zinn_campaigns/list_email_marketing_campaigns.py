from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.email_marketing_campaign_page import EmailMarketingCampaignPage
from ...models.error import Error
from ...models.list_email_marketing_campaigns_archived import ListEmailMarketingCampaignsArchived
from ...models.list_email_marketing_campaigns_sort import ListEmailMarketingCampaignsSort
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
    q: str | Unset = UNSET,
    sort: ListEmailMarketingCampaignsSort | Unset = ListEmailMarketingCampaignsSort.NEWEST,
    archived: ListEmailMarketingCampaignsArchived | Unset = ListEmailMarketingCampaignsArchived.FALSE,
    after: UUID | Unset = UNSET,
    limit: int | Unset = 50,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params["q"] = q

    json_sort: str | Unset = UNSET
    if not isinstance(sort, Unset):
        json_sort = sort.value

    params["sort"] = json_sort

    json_archived: str | Unset = UNSET
    if not isinstance(archived, Unset):
        json_archived = archived.value

    params["archived"] = json_archived

    json_after: str | Unset = UNSET
    if not isinstance(after, Unset):
        json_after = str(after)
    params["after"] = json_after

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/email-marketing/campaigns",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> EmailMarketingCampaignPage | Error | None:
    if response.status_code == 200:
        response_200 = EmailMarketingCampaignPage.from_dict(response.json())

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
) -> Response[EmailMarketingCampaignPage | Error]:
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
    sort: ListEmailMarketingCampaignsSort | Unset = ListEmailMarketingCampaignsSort.NEWEST,
    archived: ListEmailMarketingCampaignsArchived | Unset = ListEmailMarketingCampaignsArchived.FALSE,
    after: UUID | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[EmailMarketingCampaignPage | Error]:
    """E-mail campaigns, newest first, one keyset page.

     Gated on `email_marketing.view`. Each row carries `sent`, `open_rate_bps` and `click_rate_bps` (two
    grouped queries for the page). `q` narrows to names containing it.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        q (str | Unset):
        sort (ListEmailMarketingCampaignsSort | Unset):  Default:
            ListEmailMarketingCampaignsSort.NEWEST.
        archived (ListEmailMarketingCampaignsArchived | Unset):  Default:
            ListEmailMarketingCampaignsArchived.FALSE.
        after (UUID | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingCampaignPage | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        q=q,
        sort=sort,
        archived=archived,
        after=after,
        limit=limit,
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
    sort: ListEmailMarketingCampaignsSort | Unset = ListEmailMarketingCampaignsSort.NEWEST,
    archived: ListEmailMarketingCampaignsArchived | Unset = ListEmailMarketingCampaignsArchived.FALSE,
    after: UUID | Unset = UNSET,
    limit: int | Unset = 50,
) -> EmailMarketingCampaignPage | Error | None:
    """E-mail campaigns, newest first, one keyset page.

     Gated on `email_marketing.view`. Each row carries `sent`, `open_rate_bps` and `click_rate_bps` (two
    grouped queries for the page). `q` narrows to names containing it.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        q (str | Unset):
        sort (ListEmailMarketingCampaignsSort | Unset):  Default:
            ListEmailMarketingCampaignsSort.NEWEST.
        archived (ListEmailMarketingCampaignsArchived | Unset):  Default:
            ListEmailMarketingCampaignsArchived.FALSE.
        after (UUID | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingCampaignPage | Error
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
        q=q,
        sort=sort,
        archived=archived,
        after=after,
        limit=limit,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    q: str | Unset = UNSET,
    sort: ListEmailMarketingCampaignsSort | Unset = ListEmailMarketingCampaignsSort.NEWEST,
    archived: ListEmailMarketingCampaignsArchived | Unset = ListEmailMarketingCampaignsArchived.FALSE,
    after: UUID | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[EmailMarketingCampaignPage | Error]:
    """E-mail campaigns, newest first, one keyset page.

     Gated on `email_marketing.view`. Each row carries `sent`, `open_rate_bps` and `click_rate_bps` (two
    grouped queries for the page). `q` narrows to names containing it.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        q (str | Unset):
        sort (ListEmailMarketingCampaignsSort | Unset):  Default:
            ListEmailMarketingCampaignsSort.NEWEST.
        archived (ListEmailMarketingCampaignsArchived | Unset):  Default:
            ListEmailMarketingCampaignsArchived.FALSE.
        after (UUID | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingCampaignPage | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        q=q,
        sort=sort,
        archived=archived,
        after=after,
        limit=limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    q: str | Unset = UNSET,
    sort: ListEmailMarketingCampaignsSort | Unset = ListEmailMarketingCampaignsSort.NEWEST,
    archived: ListEmailMarketingCampaignsArchived | Unset = ListEmailMarketingCampaignsArchived.FALSE,
    after: UUID | Unset = UNSET,
    limit: int | Unset = 50,
) -> EmailMarketingCampaignPage | Error | None:
    """E-mail campaigns, newest first, one keyset page.

     Gated on `email_marketing.view`. Each row carries `sent`, `open_rate_bps` and `click_rate_bps` (two
    grouped queries for the page). `q` narrows to names containing it.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        q (str | Unset):
        sort (ListEmailMarketingCampaignsSort | Unset):  Default:
            ListEmailMarketingCampaignsSort.NEWEST.
        archived (ListEmailMarketingCampaignsArchived | Unset):  Default:
            ListEmailMarketingCampaignsArchived.FALSE.
        after (UUID | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingCampaignPage | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
            q=q,
            sort=sort,
            archived=archived,
            after=after,
            limit=limit,
        )
    ).parsed
