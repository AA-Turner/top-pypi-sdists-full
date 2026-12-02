from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.email_marketing_own_senders import EmailMarketingOwnSenders
from ...models.error import Error
from ...models.set_email_marketing_sms_sender_id_body import SetEmailMarketingSmsSenderIdBody
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: SetEmailMarketingSmsSenderIdBody,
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
        "method": "put",
        "url": "/v1/email-marketing/sms/sender-id",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> EmailMarketingOwnSenders | Error | None:
    if response.status_code == 200:
        response_200 = EmailMarketingOwnSenders.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[EmailMarketingOwnSenders | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SetEmailMarketingSmsSenderIdBody,
    org_id: UUID | Unset = UNSET,
) -> Response[EmailMarketingOwnSenders | Error]:
    """Set this organisation's own SMS sender name (alphanumeric sender ID).

     Gated on `email_marketing.manage`. Texts go out under the customer's OWN name, never Zinn®'s: where
    a country allows an alphanumeric sender ID (`sender_id_countries` on `GET /v1/email-marketing/sms`),
    this is the name the handset shows. 3 to 11 letters, digits or spaces, with at least one letter;
    Zinn®'s own names are refused. An empty `sender_id` clears it, and SMS to those countries is then
    refused with `own_sender_required` before any credit is taken. Refusal:
    `CAMPAIGNS_SENDER_ID_INVALID` (400, `details[].code` says why). Audited
    (`email_marketing.sms.sender_id.update`).

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SetEmailMarketingSmsSenderIdBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingOwnSenders | Error]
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
    body: SetEmailMarketingSmsSenderIdBody,
    org_id: UUID | Unset = UNSET,
) -> EmailMarketingOwnSenders | Error | None:
    """Set this organisation's own SMS sender name (alphanumeric sender ID).

     Gated on `email_marketing.manage`. Texts go out under the customer's OWN name, never Zinn®'s: where
    a country allows an alphanumeric sender ID (`sender_id_countries` on `GET /v1/email-marketing/sms`),
    this is the name the handset shows. 3 to 11 letters, digits or spaces, with at least one letter;
    Zinn®'s own names are refused. An empty `sender_id` clears it, and SMS to those countries is then
    refused with `own_sender_required` before any credit is taken. Refusal:
    `CAMPAIGNS_SENDER_ID_INVALID` (400, `details[].code` says why). Audited
    (`email_marketing.sms.sender_id.update`).

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SetEmailMarketingSmsSenderIdBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingOwnSenders | Error
    """

    return sync_detailed(
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SetEmailMarketingSmsSenderIdBody,
    org_id: UUID | Unset = UNSET,
) -> Response[EmailMarketingOwnSenders | Error]:
    """Set this organisation's own SMS sender name (alphanumeric sender ID).

     Gated on `email_marketing.manage`. Texts go out under the customer's OWN name, never Zinn®'s: where
    a country allows an alphanumeric sender ID (`sender_id_countries` on `GET /v1/email-marketing/sms`),
    this is the name the handset shows. 3 to 11 letters, digits or spaces, with at least one letter;
    Zinn®'s own names are refused. An empty `sender_id` clears it, and SMS to those countries is then
    refused with `own_sender_required` before any credit is taken. Refusal:
    `CAMPAIGNS_SENDER_ID_INVALID` (400, `details[].code` says why). Audited
    (`email_marketing.sms.sender_id.update`).

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SetEmailMarketingSmsSenderIdBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingOwnSenders | Error]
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
    body: SetEmailMarketingSmsSenderIdBody,
    org_id: UUID | Unset = UNSET,
) -> EmailMarketingOwnSenders | Error | None:
    """Set this organisation's own SMS sender name (alphanumeric sender ID).

     Gated on `email_marketing.manage`. Texts go out under the customer's OWN name, never Zinn®'s: where
    a country allows an alphanumeric sender ID (`sender_id_countries` on `GET /v1/email-marketing/sms`),
    this is the name the handset shows. 3 to 11 letters, digits or spaces, with at least one letter;
    Zinn®'s own names are refused. An empty `sender_id` clears it, and SMS to those countries is then
    refused with `own_sender_required` before any credit is taken. Refusal:
    `CAMPAIGNS_SENDER_ID_INVALID` (400, `details[].code` says why). Audited
    (`email_marketing.sms.sender_id.update`).

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SetEmailMarketingSmsSenderIdBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingOwnSenders | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
