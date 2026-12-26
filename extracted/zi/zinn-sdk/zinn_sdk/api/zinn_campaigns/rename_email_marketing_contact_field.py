from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.email_marketing_contact_field_job import EmailMarketingContactFieldJob
from ...models.error import Error
from ...models.rename_email_marketing_contact_field_body import RenameEmailMarketingContactFieldBody
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: RenameEmailMarketingContactFieldBody,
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
        "url": "/v1/email-marketing/contact-fields/rename",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> EmailMarketingContactFieldJob | Error | None:
    if response.status_code == 202:
        response_202 = EmailMarketingContactFieldJob.from_dict(response.json())

        return response_202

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

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[EmailMarketingContactFieldJob | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: RenameEmailMarketingContactFieldBody,
    org_id: UUID | Unset = UNSET,
) -> Response[EmailMarketingContactFieldJob | Error]:
    """Rename one custom field on every contact, as a background job.

     Gated on `email_marketing.manage`. Answers `202` with the job at once; the rewrite runs on a
    background worker in batches (no cap, resumable), never in the request. A contact that already has a
    value under `new_key` keeps it. `new_key` is 1 to 64 characters and cannot be `email`, `phone`,
    `mobile`, `locale`, `language` or `consented_at`. A field already being renamed or removed is `409`
    `CAMPAIGNS_FIELDBUSY`. Audit action `email_marketing.contact_field.rename`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (RenameEmailMarketingContactFieldBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingContactFieldJob | Error]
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
    body: RenameEmailMarketingContactFieldBody,
    org_id: UUID | Unset = UNSET,
) -> EmailMarketingContactFieldJob | Error | None:
    """Rename one custom field on every contact, as a background job.

     Gated on `email_marketing.manage`. Answers `202` with the job at once; the rewrite runs on a
    background worker in batches (no cap, resumable), never in the request. A contact that already has a
    value under `new_key` keeps it. `new_key` is 1 to 64 characters and cannot be `email`, `phone`,
    `mobile`, `locale`, `language` or `consented_at`. A field already being renamed or removed is `409`
    `CAMPAIGNS_FIELDBUSY`. Audit action `email_marketing.contact_field.rename`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (RenameEmailMarketingContactFieldBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingContactFieldJob | Error
    """

    return sync_detailed(
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: RenameEmailMarketingContactFieldBody,
    org_id: UUID | Unset = UNSET,
) -> Response[EmailMarketingContactFieldJob | Error]:
    """Rename one custom field on every contact, as a background job.

     Gated on `email_marketing.manage`. Answers `202` with the job at once; the rewrite runs on a
    background worker in batches (no cap, resumable), never in the request. A contact that already has a
    value under `new_key` keeps it. `new_key` is 1 to 64 characters and cannot be `email`, `phone`,
    `mobile`, `locale`, `language` or `consented_at`. A field already being renamed or removed is `409`
    `CAMPAIGNS_FIELDBUSY`. Audit action `email_marketing.contact_field.rename`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (RenameEmailMarketingContactFieldBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingContactFieldJob | Error]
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
    body: RenameEmailMarketingContactFieldBody,
    org_id: UUID | Unset = UNSET,
) -> EmailMarketingContactFieldJob | Error | None:
    """Rename one custom field on every contact, as a background job.

     Gated on `email_marketing.manage`. Answers `202` with the job at once; the rewrite runs on a
    background worker in batches (no cap, resumable), never in the request. A contact that already has a
    value under `new_key` keeps it. `new_key` is 1 to 64 characters and cannot be `email`, `phone`,
    `mobile`, `locale`, `language` or `consented_at`. A field already being renamed or removed is `409`
    `CAMPAIGNS_FIELDBUSY`. Audit action `email_marketing.contact_field.rename`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (RenameEmailMarketingContactFieldBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingContactFieldJob | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
