from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.setup_email_marketing_whatsapp_templates_body import SetupEmailMarketingWhatsappTemplatesBody
from ...models.setup_email_marketing_whatsapp_templates_response_202 import (
    SetupEmailMarketingWhatsappTemplatesResponse202,
)
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: SetupEmailMarketingWhatsappTemplatesBody | Unset = UNSET,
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
        "url": "/v1/email-marketing/whatsapp/templates/setup",
        "params": params,
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SetupEmailMarketingWhatsappTemplatesResponse202 | None:
    if response.status_code == 202:
        response_202 = SetupEmailMarketingWhatsappTemplatesResponse202.from_dict(response.json())

        return response_202

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())

        return response_400

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 402:
        response_402 = Error.from_dict(response.json())

        return response_402

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SetupEmailMarketingWhatsappTemplatesResponse202]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SetupEmailMarketingWhatsappTemplatesBody | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | SetupEmailMarketingWhatsappTemplatesResponse202]:
    """Submit our alert templates to this organisation's own WhatsApp account.

     Gated on `email_marketing.manage`. Queues (Celery) the submission of our alert templates, utility
    category, to the organisation's own WhatsApp Business Account for Meta's review. Pairs the account
    already holds are not submitted again, so a second call is harmless. Answers 202 at once; the health
    sweep stores the approved pairs. Refused with 402 when the account is not in good standing and 409
    `not_connected` when no account is connected. Audited (`email_marketing.whatsapp.template_create`).

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SetupEmailMarketingWhatsappTemplatesBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SetupEmailMarketingWhatsappTemplatesResponse202]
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
    body: SetupEmailMarketingWhatsappTemplatesBody | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Error | SetupEmailMarketingWhatsappTemplatesResponse202 | None:
    """Submit our alert templates to this organisation's own WhatsApp account.

     Gated on `email_marketing.manage`. Queues (Celery) the submission of our alert templates, utility
    category, to the organisation's own WhatsApp Business Account for Meta's review. Pairs the account
    already holds are not submitted again, so a second call is harmless. Answers 202 at once; the health
    sweep stores the approved pairs. Refused with 402 when the account is not in good standing and 409
    `not_connected` when no account is connected. Audited (`email_marketing.whatsapp.template_create`).

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SetupEmailMarketingWhatsappTemplatesBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SetupEmailMarketingWhatsappTemplatesResponse202
    """

    return sync_detailed(
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SetupEmailMarketingWhatsappTemplatesBody | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | SetupEmailMarketingWhatsappTemplatesResponse202]:
    """Submit our alert templates to this organisation's own WhatsApp account.

     Gated on `email_marketing.manage`. Queues (Celery) the submission of our alert templates, utility
    category, to the organisation's own WhatsApp Business Account for Meta's review. Pairs the account
    already holds are not submitted again, so a second call is harmless. Answers 202 at once; the health
    sweep stores the approved pairs. Refused with 402 when the account is not in good standing and 409
    `not_connected` when no account is connected. Audited (`email_marketing.whatsapp.template_create`).

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SetupEmailMarketingWhatsappTemplatesBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SetupEmailMarketingWhatsappTemplatesResponse202]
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
    body: SetupEmailMarketingWhatsappTemplatesBody | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Error | SetupEmailMarketingWhatsappTemplatesResponse202 | None:
    """Submit our alert templates to this organisation's own WhatsApp account.

     Gated on `email_marketing.manage`. Queues (Celery) the submission of our alert templates, utility
    category, to the organisation's own WhatsApp Business Account for Meta's review. Pairs the account
    already holds are not submitted again, so a second call is harmless. Answers 202 at once; the health
    sweep stores the approved pairs. Refused with 402 when the account is not in good standing and 409
    `not_connected` when no account is connected. Audited (`email_marketing.whatsapp.template_create`).

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SetupEmailMarketingWhatsappTemplatesBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SetupEmailMarketingWhatsappTemplatesResponse202
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
