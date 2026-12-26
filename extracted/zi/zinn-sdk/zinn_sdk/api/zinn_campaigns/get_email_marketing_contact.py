from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.email_marketing_contact_profile import EmailMarketingContactProfile
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    contact_id: UUID,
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
        "url": "/v1/email-marketing/contacts/{contact_id}".format(
            contact_id=quote(str(contact_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> EmailMarketingContactProfile | Error | None:
    if response.status_code == 200:
        response_200 = EmailMarketingContactProfile.from_dict(response.json())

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
) -> Response[EmailMarketingContactProfile | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    contact_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[EmailMarketingContactProfile | Error]:
    """One contact's profile, with lists, tags, consent history and last deliveries.

     Gated on `email_marketing.view`. `deliveries` holds the last 20 e-mail and the last 20 SMS
    deliveries; the full history is the contact's export. Consent `evidence` is only in the export.
    Another organisation's contact is `404`.

    Args:
        contact_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingContactProfile | Error]
    """

    kwargs = _get_kwargs(
        contact_id=contact_id,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    contact_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> EmailMarketingContactProfile | Error | None:
    """One contact's profile, with lists, tags, consent history and last deliveries.

     Gated on `email_marketing.view`. `deliveries` holds the last 20 e-mail and the last 20 SMS
    deliveries; the full history is the contact's export. Consent `evidence` is only in the export.
    Another organisation's contact is `404`.

    Args:
        contact_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingContactProfile | Error
    """

    return sync_detailed(
        contact_id=contact_id,
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    contact_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[EmailMarketingContactProfile | Error]:
    """One contact's profile, with lists, tags, consent history and last deliveries.

     Gated on `email_marketing.view`. `deliveries` holds the last 20 e-mail and the last 20 SMS
    deliveries; the full history is the contact's export. Consent `evidence` is only in the export.
    Another organisation's contact is `404`.

    Args:
        contact_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingContactProfile | Error]
    """

    kwargs = _get_kwargs(
        contact_id=contact_id,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    contact_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> EmailMarketingContactProfile | Error | None:
    """One contact's profile, with lists, tags, consent history and last deliveries.

     Gated on `email_marketing.view`. `deliveries` holds the last 20 e-mail and the last 20 SMS
    deliveries; the full history is the contact's export. Consent `evidence` is only in the export.
    Another organisation's contact is `404`.

    Args:
        contact_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingContactProfile | Error
    """

    return (
        await asyncio_detailed(
            contact_id=contact_id,
            client=client,
            org_id=org_id,
        )
    ).parsed
