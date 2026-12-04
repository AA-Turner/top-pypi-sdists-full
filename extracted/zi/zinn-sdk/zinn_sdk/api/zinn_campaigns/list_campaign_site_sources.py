from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.campaign_site_source_page import CampaignSiteSourcePage
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
    site_id: UUID | Unset = UNSET,
    connection_id: UUID | Unset = UNSET,
    after: UUID | Unset = UNSET,
    limit: int | Unset = 50,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    json_site_id: str | Unset = UNSET
    if not isinstance(site_id, Unset):
        json_site_id = str(site_id)
    params["site_id"] = json_site_id

    json_connection_id: str | Unset = UNSET
    if not isinstance(connection_id, Unset):
        json_connection_id = str(connection_id)
    params["connection_id"] = json_connection_id

    json_after: str | Unset = UNSET
    if not isinstance(after, Unset):
        json_after = str(after)
    params["after"] = json_after

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/email-marketing/site-sources",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> CampaignSiteSourcePage | Error | None:
    if response.status_code == 200:
        response_200 = CampaignSiteSourcePage.from_dict(response.json())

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
) -> Response[CampaignSiteSourcePage | Error]:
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
    site_id: UUID | Unset = UNSET,
    connection_id: UUID | Unset = UNSET,
    after: UUID | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[CampaignSiteSourcePage | Error]:
    """The organisation's site contact sources (a hosted site's table feeding a list).

     Gated on `email_marketing.view`. One keyset page; pass `next_after` as `after`. `site_id` narrows to
    one site, `connection_id` to one external database. §14b.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        site_id (UUID | Unset):
        connection_id (UUID | Unset):
        after (UUID | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CampaignSiteSourcePage | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        site_id=site_id,
        connection_id=connection_id,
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
    site_id: UUID | Unset = UNSET,
    connection_id: UUID | Unset = UNSET,
    after: UUID | Unset = UNSET,
    limit: int | Unset = 50,
) -> CampaignSiteSourcePage | Error | None:
    """The organisation's site contact sources (a hosted site's table feeding a list).

     Gated on `email_marketing.view`. One keyset page; pass `next_after` as `after`. `site_id` narrows to
    one site, `connection_id` to one external database. §14b.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        site_id (UUID | Unset):
        connection_id (UUID | Unset):
        after (UUID | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CampaignSiteSourcePage | Error
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
        site_id=site_id,
        connection_id=connection_id,
        after=after,
        limit=limit,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    site_id: UUID | Unset = UNSET,
    connection_id: UUID | Unset = UNSET,
    after: UUID | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[CampaignSiteSourcePage | Error]:
    """The organisation's site contact sources (a hosted site's table feeding a list).

     Gated on `email_marketing.view`. One keyset page; pass `next_after` as `after`. `site_id` narrows to
    one site, `connection_id` to one external database. §14b.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        site_id (UUID | Unset):
        connection_id (UUID | Unset):
        after (UUID | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CampaignSiteSourcePage | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        site_id=site_id,
        connection_id=connection_id,
        after=after,
        limit=limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    site_id: UUID | Unset = UNSET,
    connection_id: UUID | Unset = UNSET,
    after: UUID | Unset = UNSET,
    limit: int | Unset = 50,
) -> CampaignSiteSourcePage | Error | None:
    """The organisation's site contact sources (a hosted site's table feeding a list).

     Gated on `email_marketing.view`. One keyset page; pass `next_after` as `after`. `site_id` narrows to
    one site, `connection_id` to one external database. §14b.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        site_id (UUID | Unset):
        connection_id (UUID | Unset):
        after (UUID | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CampaignSiteSourcePage | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
            site_id=site_id,
            connection_id=connection_id,
            after=after,
            limit=limit,
        )
    ).parsed
