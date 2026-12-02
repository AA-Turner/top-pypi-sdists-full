from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.create_email_marketing_whatsapp_template_body import CreateEmailMarketingWhatsappTemplateBody
from ...models.email_marketing_whatsapp_template import EmailMarketingWhatsappTemplate
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: CreateEmailMarketingWhatsappTemplateBody,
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
        "url": "/v1/email-marketing/whatsapp/templates",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> EmailMarketingWhatsappTemplate | Error | None:
    if response.status_code == 201:
        response_201 = EmailMarketingWhatsappTemplate.from_dict(response.json())

        return response_201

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[EmailMarketingWhatsappTemplate | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: CreateEmailMarketingWhatsappTemplateBody,
    org_id: UUID | Unset = UNSET,
) -> Response[EmailMarketingWhatsappTemplate | Error]:
    """Submit a template for Meta's review.

     Gated on `email_marketing.manage`. Submits ONE template language to Meta for review (free; Meta
    usually decides within minutes to a day). The body may carry positional placeholders `{{1}}`,
    `{{2}}` and so on, numbered from 1 in order of appearance with no gap or repeat, and `examples`
    carries ONE example value per placeholder in the same order (sent to Meta as the body's
    `example.body_text`; a plain body sends none). Refusal `CAMPAIGNS_WHATSAPP_TEMPLATE_REFUSED`
    (`details[].code`: `name_invalid`, `language_invalid`, `category_invalid`, `body_invalid`,
    `placeholders_invalid` (a gap, a repeat, a wrong order, or a named or malformed placeholder),
    `examples_invalid` (not exactly one non-blank example per placeholder), `duplicate`, `refused`,
    `not_connected` 409, `unavailable` 503, `token_expired`); a refused body makes no Meta call. Audited
    (`email_marketing.whatsapp.template_create`).

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CreateEmailMarketingWhatsappTemplateBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingWhatsappTemplate | Error]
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
    body: CreateEmailMarketingWhatsappTemplateBody,
    org_id: UUID | Unset = UNSET,
) -> EmailMarketingWhatsappTemplate | Error | None:
    """Submit a template for Meta's review.

     Gated on `email_marketing.manage`. Submits ONE template language to Meta for review (free; Meta
    usually decides within minutes to a day). The body may carry positional placeholders `{{1}}`,
    `{{2}}` and so on, numbered from 1 in order of appearance with no gap or repeat, and `examples`
    carries ONE example value per placeholder in the same order (sent to Meta as the body's
    `example.body_text`; a plain body sends none). Refusal `CAMPAIGNS_WHATSAPP_TEMPLATE_REFUSED`
    (`details[].code`: `name_invalid`, `language_invalid`, `category_invalid`, `body_invalid`,
    `placeholders_invalid` (a gap, a repeat, a wrong order, or a named or malformed placeholder),
    `examples_invalid` (not exactly one non-blank example per placeholder), `duplicate`, `refused`,
    `not_connected` 409, `unavailable` 503, `token_expired`); a refused body makes no Meta call. Audited
    (`email_marketing.whatsapp.template_create`).

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CreateEmailMarketingWhatsappTemplateBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingWhatsappTemplate | Error
    """

    return sync_detailed(
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: CreateEmailMarketingWhatsappTemplateBody,
    org_id: UUID | Unset = UNSET,
) -> Response[EmailMarketingWhatsappTemplate | Error]:
    """Submit a template for Meta's review.

     Gated on `email_marketing.manage`. Submits ONE template language to Meta for review (free; Meta
    usually decides within minutes to a day). The body may carry positional placeholders `{{1}}`,
    `{{2}}` and so on, numbered from 1 in order of appearance with no gap or repeat, and `examples`
    carries ONE example value per placeholder in the same order (sent to Meta as the body's
    `example.body_text`; a plain body sends none). Refusal `CAMPAIGNS_WHATSAPP_TEMPLATE_REFUSED`
    (`details[].code`: `name_invalid`, `language_invalid`, `category_invalid`, `body_invalid`,
    `placeholders_invalid` (a gap, a repeat, a wrong order, or a named or malformed placeholder),
    `examples_invalid` (not exactly one non-blank example per placeholder), `duplicate`, `refused`,
    `not_connected` 409, `unavailable` 503, `token_expired`); a refused body makes no Meta call. Audited
    (`email_marketing.whatsapp.template_create`).

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CreateEmailMarketingWhatsappTemplateBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingWhatsappTemplate | Error]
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
    body: CreateEmailMarketingWhatsappTemplateBody,
    org_id: UUID | Unset = UNSET,
) -> EmailMarketingWhatsappTemplate | Error | None:
    """Submit a template for Meta's review.

     Gated on `email_marketing.manage`. Submits ONE template language to Meta for review (free; Meta
    usually decides within minutes to a day). The body may carry positional placeholders `{{1}}`,
    `{{2}}` and so on, numbered from 1 in order of appearance with no gap or repeat, and `examples`
    carries ONE example value per placeholder in the same order (sent to Meta as the body's
    `example.body_text`; a plain body sends none). Refusal `CAMPAIGNS_WHATSAPP_TEMPLATE_REFUSED`
    (`details[].code`: `name_invalid`, `language_invalid`, `category_invalid`, `body_invalid`,
    `placeholders_invalid` (a gap, a repeat, a wrong order, or a named or malformed placeholder),
    `examples_invalid` (not exactly one non-blank example per placeholder), `duplicate`, `refused`,
    `not_connected` 409, `unavailable` 503, `token_expired`); a refused body makes no Meta call. Audited
    (`email_marketing.whatsapp.template_create`).

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CreateEmailMarketingWhatsappTemplateBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingWhatsappTemplate | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
