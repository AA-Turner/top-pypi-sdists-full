from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.email_marketing_contact_page import EmailMarketingContactPage
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
    after: UUID | Unset = UNSET,
    list_id: UUID | Unset = UNSET,
    tag: UUID | Unset = UNSET,
    q: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    json_after: str | Unset = UNSET
    if not isinstance(after, Unset):
        json_after = str(after)
    params["after"] = json_after

    json_list_id: str | Unset = UNSET
    if not isinstance(list_id, Unset):
        json_list_id = str(list_id)
    params["list_id"] = json_list_id

    json_tag: str | Unset = UNSET
    if not isinstance(tag, Unset):
        json_tag = str(tag)
    params["tag"] = json_tag

    params["q"] = q

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/email-marketing/contacts",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> EmailMarketingContactPage | Error | None:
    if response.status_code == 200:
        response_200 = EmailMarketingContactPage.from_dict(response.json())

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
) -> Response[EmailMarketingContactPage | Error]:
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
    after: UUID | Unset = UNSET,
    list_id: UUID | Unset = UNSET,
    tag: UUID | Unset = UNSET,
    q: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[EmailMarketingContactPage | Error]:
    """The organisation's contacts, one keyset page at a time.

     Gated on `email_marketing.view`. Ordered by id; pass the previous page's `next_after` as `after` to
    read the next page. Every contact is reachable this way — `limit` is a page size, not a cap.
    `list_id` narrows the page to one list's members (subscribed or unsubscribed from that list);
    another organisation's list reads as an empty page.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        after (UUID | Unset):
        list_id (UUID | Unset):
        tag (UUID | Unset):
        q (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingContactPage | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        after=after,
        list_id=list_id,
        tag=tag,
        q=q,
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
    after: UUID | Unset = UNSET,
    list_id: UUID | Unset = UNSET,
    tag: UUID | Unset = UNSET,
    q: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> EmailMarketingContactPage | Error | None:
    """The organisation's contacts, one keyset page at a time.

     Gated on `email_marketing.view`. Ordered by id; pass the previous page's `next_after` as `after` to
    read the next page. Every contact is reachable this way — `limit` is a page size, not a cap.
    `list_id` narrows the page to one list's members (subscribed or unsubscribed from that list);
    another organisation's list reads as an empty page.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        after (UUID | Unset):
        list_id (UUID | Unset):
        tag (UUID | Unset):
        q (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingContactPage | Error
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
        after=after,
        list_id=list_id,
        tag=tag,
        q=q,
        limit=limit,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    after: UUID | Unset = UNSET,
    list_id: UUID | Unset = UNSET,
    tag: UUID | Unset = UNSET,
    q: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[EmailMarketingContactPage | Error]:
    """The organisation's contacts, one keyset page at a time.

     Gated on `email_marketing.view`. Ordered by id; pass the previous page's `next_after` as `after` to
    read the next page. Every contact is reachable this way — `limit` is a page size, not a cap.
    `list_id` narrows the page to one list's members (subscribed or unsubscribed from that list);
    another organisation's list reads as an empty page.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        after (UUID | Unset):
        list_id (UUID | Unset):
        tag (UUID | Unset):
        q (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingContactPage | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        after=after,
        list_id=list_id,
        tag=tag,
        q=q,
        limit=limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    after: UUID | Unset = UNSET,
    list_id: UUID | Unset = UNSET,
    tag: UUID | Unset = UNSET,
    q: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> EmailMarketingContactPage | Error | None:
    """The organisation's contacts, one keyset page at a time.

     Gated on `email_marketing.view`. Ordered by id; pass the previous page's `next_after` as `after` to
    read the next page. Every contact is reachable this way — `limit` is a page size, not a cap.
    `list_id` narrows the page to one list's members (subscribed or unsubscribed from that list);
    another organisation's list reads as an empty page.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        after (UUID | Unset):
        list_id (UUID | Unset):
        tag (UUID | Unset):
        q (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingContactPage | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
            after=after,
            list_id=list_id,
            tag=tag,
            q=q,
            limit=limit,
        )
    ).parsed
