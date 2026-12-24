from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.email_marketing_cold_mail_domain import EmailMarketingColdMailDomain
from ...models.email_marketing_cold_mail_domain_create import EmailMarketingColdMailDomainCreate
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: EmailMarketingColdMailDomainCreate,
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
        "url": "/v1/email-marketing/cold/mail-domains",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> EmailMarketingColdMailDomain | Error | None:
    if response.status_code == 201:
        response_201 = EmailMarketingColdMailDomain.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[EmailMarketingColdMailDomain | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: EmailMarketingColdMailDomainCreate,
    org_id: UUID | Unset = UNSET,
) -> Response[EmailMarketingColdMailDomain | Error]:
    """Add a sending domain (bought through Zinn® Domains, already ours, or external).

     Gated on `email_marketing.manage`. Nothing is bought here: a `bought` or `zinn_registered` domain
    must already be a Zinn® Domains domain of the organisation (the normal domain checkout, paid first),
    else `422` `refusal.campaigns.mailDomainNotRegistered`. Connecting moves ALL of a domain's DNS, so
    the main site domain, a domain with a website and a domain with email are refused (`422`,
    `refusal.campaigns.mailDomain*`). Idempotent per organisation and domain. `404`
    (`refusal.campaigns.gone`) when the caller has no acting organisation.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (EmailMarketingColdMailDomainCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingColdMailDomain | Error]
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
    body: EmailMarketingColdMailDomainCreate,
    org_id: UUID | Unset = UNSET,
) -> EmailMarketingColdMailDomain | Error | None:
    """Add a sending domain (bought through Zinn® Domains, already ours, or external).

     Gated on `email_marketing.manage`. Nothing is bought here: a `bought` or `zinn_registered` domain
    must already be a Zinn® Domains domain of the organisation (the normal domain checkout, paid first),
    else `422` `refusal.campaigns.mailDomainNotRegistered`. Connecting moves ALL of a domain's DNS, so
    the main site domain, a domain with a website and a domain with email are refused (`422`,
    `refusal.campaigns.mailDomain*`). Idempotent per organisation and domain. `404`
    (`refusal.campaigns.gone`) when the caller has no acting organisation.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (EmailMarketingColdMailDomainCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingColdMailDomain | Error
    """

    return sync_detailed(
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: EmailMarketingColdMailDomainCreate,
    org_id: UUID | Unset = UNSET,
) -> Response[EmailMarketingColdMailDomain | Error]:
    """Add a sending domain (bought through Zinn® Domains, already ours, or external).

     Gated on `email_marketing.manage`. Nothing is bought here: a `bought` or `zinn_registered` domain
    must already be a Zinn® Domains domain of the organisation (the normal domain checkout, paid first),
    else `422` `refusal.campaigns.mailDomainNotRegistered`. Connecting moves ALL of a domain's DNS, so
    the main site domain, a domain with a website and a domain with email are refused (`422`,
    `refusal.campaigns.mailDomain*`). Idempotent per organisation and domain. `404`
    (`refusal.campaigns.gone`) when the caller has no acting organisation.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (EmailMarketingColdMailDomainCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingColdMailDomain | Error]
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
    body: EmailMarketingColdMailDomainCreate,
    org_id: UUID | Unset = UNSET,
) -> EmailMarketingColdMailDomain | Error | None:
    """Add a sending domain (bought through Zinn® Domains, already ours, or external).

     Gated on `email_marketing.manage`. Nothing is bought here: a `bought` or `zinn_registered` domain
    must already be a Zinn® Domains domain of the organisation (the normal domain checkout, paid first),
    else `422` `refusal.campaigns.mailDomainNotRegistered`. Connecting moves ALL of a domain's DNS, so
    the main site domain, a domain with a website and a domain with email are refused (`422`,
    `refusal.campaigns.mailDomain*`). Idempotent per organisation and domain. `404`
    (`refusal.campaigns.gone`) when the caller has no acting organisation.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (EmailMarketingColdMailDomainCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingColdMailDomain | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
