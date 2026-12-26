from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.email_marketing_contact_field_list import EmailMarketingContactFieldList
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/email-marketing/contact-fields",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> EmailMarketingContactFieldList | Error | None:
    if response.status_code == 200:
        response_200 = EmailMarketingContactFieldList.from_dict(response.json())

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


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[EmailMarketingContactFieldList | Error]:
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
) -> Response[EmailMarketingContactFieldList | Error]:
    """The custom fields the organisation's contacts carry, with counts and running jobs.

     field manager. Gated on `email_marketing.view`. A custom field is a key in a contact's `attributes`
    (an imported column that is not email, mobile, language or consent date); `data` lists every key
    with how many contacts carry it, most used first (up to 500). `jobs` lists the organisation's recent
    rename/remove jobs, newest first; a running job carries `remaining`, the live count of contacts
    still holding the old key.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingContactFieldList | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> EmailMarketingContactFieldList | Error | None:
    """The custom fields the organisation's contacts carry, with counts and running jobs.

     field manager. Gated on `email_marketing.view`. A custom field is a key in a contact's `attributes`
    (an imported column that is not email, mobile, language or consent date); `data` lists every key
    with how many contacts carry it, most used first (up to 500). `jobs` lists the organisation's recent
    rename/remove jobs, newest first; a running job carries `remaining`, the live count of contacts
    still holding the old key.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingContactFieldList | Error
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[EmailMarketingContactFieldList | Error]:
    """The custom fields the organisation's contacts carry, with counts and running jobs.

     field manager. Gated on `email_marketing.view`. A custom field is a key in a contact's `attributes`
    (an imported column that is not email, mobile, language or consent date); `data` lists every key
    with how many contacts carry it, most used first (up to 500). `jobs` lists the organisation's recent
    rename/remove jobs, newest first; a running job carries `remaining`, the live count of contacts
    still holding the old key.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingContactFieldList | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> EmailMarketingContactFieldList | Error | None:
    """The custom fields the organisation's contacts carry, with counts and running jobs.

     field manager. Gated on `email_marketing.view`. A custom field is a key in a contact's `attributes`
    (an imported column that is not email, mobile, language or consent date); `data` lists every key
    with how many contacts carry it, most used first (up to 500). `jobs` lists the organisation's recent
    rename/remove jobs, newest first; a running job carries `remaining`, the live count of contacts
    still holding the old key.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingContactFieldList | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
        )
    ).parsed
