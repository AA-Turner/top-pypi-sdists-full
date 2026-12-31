from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.email_marketing_cold_import import EmailMarketingColdImport
from ...models.email_marketing_cold_import_create import EmailMarketingColdImportCreate
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: EmailMarketingColdImportCreate,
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
        "url": "/v1/email-marketing/cold/imports",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> EmailMarketingColdImport | Error | None:
    if response.status_code == 202:
        response_202 = EmailMarketingColdImport.from_dict(response.json())

        return response_202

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

    if response.status_code == 413:
        response_413 = Error.from_dict(response.json())

        return response_413

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[EmailMarketingColdImport | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: EmailMarketingColdImportCreate,
    org_id: UUID | Unset = UNSET,
) -> Response[EmailMarketingColdImport | Error]:
    """Import business leads for Cold Outreach (checked in the background).

     Gated on `email_marketing.manage`. `attested` must be `true` (except with `source` `gmail_addon`,
    see `receiver_agreed`): the caller confirms the statement in `attestation` on `GET /v1/email-
    marketing/cold` (business contacts, a legitimate interest, published or provided business
    addresses); it is stored word for word with who confirmed it. Answers `202` at once; a durable
    workflow then checks every row (syntax, duplicates, the country rule from the `country` column or
    else the country-code domain, business addresses, the organisation's suppression list and the
    platform complaint list, then MX). Read `GET imports/{id}` for progress and the verdict of every
    refused row. At most `max_import_rows` rows per request: send a bigger file as several imports.
    Callable from the public API with a per-organisation API key that holds `email_marketing.manage`;
    the attestation is then recorded as `api_key:<prefix>`. `404` (`refusal.campaigns.gone`) when the
    caller has no acting organisation.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (EmailMarketingColdImportCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingColdImport | Error]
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
    body: EmailMarketingColdImportCreate,
    org_id: UUID | Unset = UNSET,
) -> EmailMarketingColdImport | Error | None:
    """Import business leads for Cold Outreach (checked in the background).

     Gated on `email_marketing.manage`. `attested` must be `true` (except with `source` `gmail_addon`,
    see `receiver_agreed`): the caller confirms the statement in `attestation` on `GET /v1/email-
    marketing/cold` (business contacts, a legitimate interest, published or provided business
    addresses); it is stored word for word with who confirmed it. Answers `202` at once; a durable
    workflow then checks every row (syntax, duplicates, the country rule from the `country` column or
    else the country-code domain, business addresses, the organisation's suppression list and the
    platform complaint list, then MX). Read `GET imports/{id}` for progress and the verdict of every
    refused row. At most `max_import_rows` rows per request: send a bigger file as several imports.
    Callable from the public API with a per-organisation API key that holds `email_marketing.manage`;
    the attestation is then recorded as `api_key:<prefix>`. `404` (`refusal.campaigns.gone`) when the
    caller has no acting organisation.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (EmailMarketingColdImportCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingColdImport | Error
    """

    return sync_detailed(
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: EmailMarketingColdImportCreate,
    org_id: UUID | Unset = UNSET,
) -> Response[EmailMarketingColdImport | Error]:
    """Import business leads for Cold Outreach (checked in the background).

     Gated on `email_marketing.manage`. `attested` must be `true` (except with `source` `gmail_addon`,
    see `receiver_agreed`): the caller confirms the statement in `attestation` on `GET /v1/email-
    marketing/cold` (business contacts, a legitimate interest, published or provided business
    addresses); it is stored word for word with who confirmed it. Answers `202` at once; a durable
    workflow then checks every row (syntax, duplicates, the country rule from the `country` column or
    else the country-code domain, business addresses, the organisation's suppression list and the
    platform complaint list, then MX). Read `GET imports/{id}` for progress and the verdict of every
    refused row. At most `max_import_rows` rows per request: send a bigger file as several imports.
    Callable from the public API with a per-organisation API key that holds `email_marketing.manage`;
    the attestation is then recorded as `api_key:<prefix>`. `404` (`refusal.campaigns.gone`) when the
    caller has no acting organisation.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (EmailMarketingColdImportCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingColdImport | Error]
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
    body: EmailMarketingColdImportCreate,
    org_id: UUID | Unset = UNSET,
) -> EmailMarketingColdImport | Error | None:
    """Import business leads for Cold Outreach (checked in the background).

     Gated on `email_marketing.manage`. `attested` must be `true` (except with `source` `gmail_addon`,
    see `receiver_agreed`): the caller confirms the statement in `attestation` on `GET /v1/email-
    marketing/cold` (business contacts, a legitimate interest, published or provided business
    addresses); it is stored word for word with who confirmed it. Answers `202` at once; a durable
    workflow then checks every row (syntax, duplicates, the country rule from the `country` column or
    else the country-code domain, business addresses, the organisation's suppression list and the
    platform complaint list, then MX). Read `GET imports/{id}` for progress and the verdict of every
    refused row. At most `max_import_rows` rows per request: send a bigger file as several imports.
    Callable from the public API with a per-organisation API key that holds `email_marketing.manage`;
    the attestation is then recorded as `api_key:<prefix>`. `404` (`refusal.campaigns.gone`) when the
    caller has no acting organisation.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (EmailMarketingColdImportCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingColdImport | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
