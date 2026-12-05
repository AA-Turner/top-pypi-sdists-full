from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.delete_email_marketing_list_response_200 import DeleteEmailMarketingListResponse200
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    list_id: UUID,
    *,
    org_id: UUID | Unset = UNSET,
    delete_contacts: bool | Unset = False,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params["delete_contacts"] = delete_contacts

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/v1/email-marketing/lists/{list_id}".format(
            list_id=quote(str(list_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> DeleteEmailMarketingListResponse200 | Error | None:
    if response.status_code == 200:
        response_200 = DeleteEmailMarketingListResponse200.from_dict(response.json())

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

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[DeleteEmailMarketingListResponse200 | Error]:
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
    org_id: UUID | Unset = UNSET,
    delete_contacts: bool | Unset = False,
) -> Response[DeleteEmailMarketingListResponse200 | Error]:
    """Delete a list, and optionally the contacts that are on no other list.

     P6b-026. Gated on `email_marketing.manage`. The list and its memberships are removed; campaigns that
    used it keep their record and lose the link (`campaigns_detached`). With `delete_contacts=true` the
    list's contacts that are on NO other list are deleted too, except a contact who unsubscribed,
    bounced or complained: that record is what keeps them from being mailed again
    (`contacts_kept_suppressed`). Refused with `409` `CAMPAIGNS_DELETELISTINUSE` while a sending or
    paused campaign uses the list. Audit action `email_marketing.list.delete`.

    Args:
        list_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        delete_contacts (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DeleteEmailMarketingListResponse200 | Error]
    """

    kwargs = _get_kwargs(
        list_id=list_id,
        org_id=org_id,
        delete_contacts=delete_contacts,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    list_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    delete_contacts: bool | Unset = False,
) -> DeleteEmailMarketingListResponse200 | Error | None:
    """Delete a list, and optionally the contacts that are on no other list.

     P6b-026. Gated on `email_marketing.manage`. The list and its memberships are removed; campaigns that
    used it keep their record and lose the link (`campaigns_detached`). With `delete_contacts=true` the
    list's contacts that are on NO other list are deleted too, except a contact who unsubscribed,
    bounced or complained: that record is what keeps them from being mailed again
    (`contacts_kept_suppressed`). Refused with `409` `CAMPAIGNS_DELETELISTINUSE` while a sending or
    paused campaign uses the list. Audit action `email_marketing.list.delete`.

    Args:
        list_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        delete_contacts (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DeleteEmailMarketingListResponse200 | Error
    """

    return sync_detailed(
        list_id=list_id,
        client=client,
        org_id=org_id,
        delete_contacts=delete_contacts,
    ).parsed


async def asyncio_detailed(
    list_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    delete_contacts: bool | Unset = False,
) -> Response[DeleteEmailMarketingListResponse200 | Error]:
    """Delete a list, and optionally the contacts that are on no other list.

     P6b-026. Gated on `email_marketing.manage`. The list and its memberships are removed; campaigns that
    used it keep their record and lose the link (`campaigns_detached`). With `delete_contacts=true` the
    list's contacts that are on NO other list are deleted too, except a contact who unsubscribed,
    bounced or complained: that record is what keeps them from being mailed again
    (`contacts_kept_suppressed`). Refused with `409` `CAMPAIGNS_DELETELISTINUSE` while a sending or
    paused campaign uses the list. Audit action `email_marketing.list.delete`.

    Args:
        list_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        delete_contacts (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DeleteEmailMarketingListResponse200 | Error]
    """

    kwargs = _get_kwargs(
        list_id=list_id,
        org_id=org_id,
        delete_contacts=delete_contacts,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    list_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    delete_contacts: bool | Unset = False,
) -> DeleteEmailMarketingListResponse200 | Error | None:
    """Delete a list, and optionally the contacts that are on no other list.

     P6b-026. Gated on `email_marketing.manage`. The list and its memberships are removed; campaigns that
    used it keep their record and lose the link (`campaigns_detached`). With `delete_contacts=true` the
    list's contacts that are on NO other list are deleted too, except a contact who unsubscribed,
    bounced or complained: that record is what keeps them from being mailed again
    (`contacts_kept_suppressed`). Refused with `409` `CAMPAIGNS_DELETELISTINUSE` while a sending or
    paused campaign uses the list. Audit action `email_marketing.list.delete`.

    Args:
        list_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        delete_contacts (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DeleteEmailMarketingListResponse200 | Error
    """

    return (
        await asyncio_detailed(
            list_id=list_id,
            client=client,
            org_id=org_id,
            delete_contacts=delete_contacts,
        )
    ).parsed
