from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.add_email_marketing_list_members_body import AddEmailMarketingListMembersBody
from ...models.add_email_marketing_list_members_response_200 import AddEmailMarketingListMembersResponse200
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    list_id: UUID,
    *,
    body: AddEmailMarketingListMembersBody,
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
        "url": "/v1/email-marketing/lists/{list_id}/members".format(
            list_id=quote(str(list_id), safe=""),
        ),
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AddEmailMarketingListMembersResponse200 | Error | None:
    if response.status_code == 200:
        response_200 = AddEmailMarketingListMembersResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())

        return response_400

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
) -> Response[AddEmailMarketingListMembersResponse200 | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    list_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AddEmailMarketingListMembersBody,
    org_id: UUID | Unset = UNSET,
) -> Response[AddEmailMarketingListMembersResponse200 | Error]:
    """Add contacts to a list by e-mail address (at most 1,000 a request).

     Gated on `email_marketing.manage`. Only existing contacts (imported with a consent record) are
    added; addresses that are not contacts come back in `not_contacts`. A contact who unsubscribed from
    this list stays unsubscribed.

    Args:
        list_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AddEmailMarketingListMembersBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AddEmailMarketingListMembersResponse200 | Error]
    """

    kwargs = _get_kwargs(
        list_id=list_id,
        body=body,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    list_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AddEmailMarketingListMembersBody,
    org_id: UUID | Unset = UNSET,
) -> AddEmailMarketingListMembersResponse200 | Error | None:
    """Add contacts to a list by e-mail address (at most 1,000 a request).

     Gated on `email_marketing.manage`. Only existing contacts (imported with a consent record) are
    added; addresses that are not contacts come back in `not_contacts`. A contact who unsubscribed from
    this list stays unsubscribed.

    Args:
        list_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AddEmailMarketingListMembersBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AddEmailMarketingListMembersResponse200 | Error
    """

    return sync_detailed(
        list_id=list_id,
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    list_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AddEmailMarketingListMembersBody,
    org_id: UUID | Unset = UNSET,
) -> Response[AddEmailMarketingListMembersResponse200 | Error]:
    """Add contacts to a list by e-mail address (at most 1,000 a request).

     Gated on `email_marketing.manage`. Only existing contacts (imported with a consent record) are
    added; addresses that are not contacts come back in `not_contacts`. A contact who unsubscribed from
    this list stays unsubscribed.

    Args:
        list_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AddEmailMarketingListMembersBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AddEmailMarketingListMembersResponse200 | Error]
    """

    kwargs = _get_kwargs(
        list_id=list_id,
        body=body,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    list_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AddEmailMarketingListMembersBody,
    org_id: UUID | Unset = UNSET,
) -> AddEmailMarketingListMembersResponse200 | Error | None:
    """Add contacts to a list by e-mail address (at most 1,000 a request).

     Gated on `email_marketing.manage`. Only existing contacts (imported with a consent record) are
    added; addresses that are not contacts come back in `not_contacts`. A contact who unsubscribed from
    this list stays unsubscribed.

    Args:
        list_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AddEmailMarketingListMembersBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AddEmailMarketingListMembersResponse200 | Error
    """

    return (
        await asyncio_detailed(
            list_id=list_id,
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
