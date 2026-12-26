from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
    list_id: UUID | Unset = UNSET,
    tag: UUID | Unset = UNSET,
    q: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    json_list_id: str | Unset = UNSET
    if not isinstance(list_id, Unset):
        json_list_id = str(list_id)
    params["list_id"] = json_list_id

    json_tag: str | Unset = UNSET
    if not isinstance(tag, Unset):
        json_tag = str(tag)
    params["tag"] = json_tag

    params["q"] = q

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/email-marketing/contacts/export",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | str | None:
    if response.status_code == 200:
        response_200 = response.text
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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | str]:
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
    list_id: UUID | Unset = UNSET,
    tag: UUID | Unset = UNSET,
    q: str | Unset = UNSET,
) -> Response[Error | str]:
    """Download the organisation's contacts as CSV, with the contacts list's filters.

     Gated on `email_marketing.manage`. Streams every matching contact (no cap): columns
    `id,email,phone,locale,status,tags,created_at`, tags joined with `;`, then one column per custom
    field the organisation's contacts carry (most used first, headed by the field's name, so the file
    imports back; a non-text value is written as JSON). `list_id`, `tag` and `q` filter exactly as on
    the contacts list. A cell starting with `=`, `+`, `-` or `@` is prefixed with `'` so a spreadsheet
    never runs it. Audit action `email_marketing.contacts.export`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        list_id (UUID | Unset):
        tag (UUID | Unset):
        q (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | str]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        list_id=list_id,
        tag=tag,
        q=q,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    list_id: UUID | Unset = UNSET,
    tag: UUID | Unset = UNSET,
    q: str | Unset = UNSET,
) -> Error | str | None:
    """Download the organisation's contacts as CSV, with the contacts list's filters.

     Gated on `email_marketing.manage`. Streams every matching contact (no cap): columns
    `id,email,phone,locale,status,tags,created_at`, tags joined with `;`, then one column per custom
    field the organisation's contacts carry (most used first, headed by the field's name, so the file
    imports back; a non-text value is written as JSON). `list_id`, `tag` and `q` filter exactly as on
    the contacts list. A cell starting with `=`, `+`, `-` or `@` is prefixed with `'` so a spreadsheet
    never runs it. Audit action `email_marketing.contacts.export`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        list_id (UUID | Unset):
        tag (UUID | Unset):
        q (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | str
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
        list_id=list_id,
        tag=tag,
        q=q,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    list_id: UUID | Unset = UNSET,
    tag: UUID | Unset = UNSET,
    q: str | Unset = UNSET,
) -> Response[Error | str]:
    """Download the organisation's contacts as CSV, with the contacts list's filters.

     Gated on `email_marketing.manage`. Streams every matching contact (no cap): columns
    `id,email,phone,locale,status,tags,created_at`, tags joined with `;`, then one column per custom
    field the organisation's contacts carry (most used first, headed by the field's name, so the file
    imports back; a non-text value is written as JSON). `list_id`, `tag` and `q` filter exactly as on
    the contacts list. A cell starting with `=`, `+`, `-` or `@` is prefixed with `'` so a spreadsheet
    never runs it. Audit action `email_marketing.contacts.export`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        list_id (UUID | Unset):
        tag (UUID | Unset):
        q (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | str]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        list_id=list_id,
        tag=tag,
        q=q,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    list_id: UUID | Unset = UNSET,
    tag: UUID | Unset = UNSET,
    q: str | Unset = UNSET,
) -> Error | str | None:
    """Download the organisation's contacts as CSV, with the contacts list's filters.

     Gated on `email_marketing.manage`. Streams every matching contact (no cap): columns
    `id,email,phone,locale,status,tags,created_at`, tags joined with `;`, then one column per custom
    field the organisation's contacts carry (most used first, headed by the field's name, so the file
    imports back; a non-text value is written as JSON). `list_id`, `tag` and `q` filter exactly as on
    the contacts list. A cell starting with `=`, `+`, `-` or `@` is prefixed with `'` so a spreadsheet
    never runs it. Audit action `email_marketing.contacts.export`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        list_id (UUID | Unset):
        tag (UUID | Unset):
        q (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | str
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
            list_id=list_id,
            tag=tag,
            q=q,
        )
    ).parsed
