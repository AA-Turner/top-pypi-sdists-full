from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.connect_email_marketing_whatsapp_body import ConnectEmailMarketingWhatsappBody
from ...models.email_marketing_own_senders import EmailMarketingOwnSenders
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: ConnectEmailMarketingWhatsappBody,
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
        "url": "/v1/email-marketing/whatsapp/connection",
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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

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
    body: ConnectEmailMarketingWhatsappBody,
    org_id: UUID | Unset = UNSET,
) -> Response[EmailMarketingOwnSenders | Error]:
    """Connect this organisation's own WhatsApp Business Account (Meta Embedded Signup).

     Gated on `email_marketing.manage`. WhatsApp messages go out from the customer's OWN WhatsApp
    Business Account, never Zinn®'s. The dashboard opens Meta's Embedded Signup window with
    `whatsapp_signup.app_id` and `whatsapp_signup.config_id` from `GET /v1/email-marketing/sms`, and
    sends what it returns: the one-time `code`, the `waba_id` and the `phone_number_id`. The engine
    exchanges the code for the business token, checks the phone is on that account, subscribes our app
    to it and registers the phone; nothing is stored unless every step passes. The token is kept in
    Vault and never returned. Zinn®'s own accounts are refused. Refusal:
    `CAMPAIGNS_WHATSAPP_CONNECT_FAILED` (400, or 503 when signup is not set up or Meta did not answer;
    `details[].code` is one of `not_configured`, `ids_invalid`, `not_in_good_standing` (the account is
    suspended or closed), `house_account`, `code_invalid`, `token_invalid`, `waba_not_shared`,
    `phone_not_on_waba`, `subscribe_failed`, `register_failed`, `vendor_unavailable`). Audited
    (`email_marketing.whatsapp.connect`). Instead of `code`, the customer may paste a Meta System User
    `access_token` (no app secret needed): it is checked against their phone number first, and one Meta
    rejects is refused as `token_invalid` with `details[].failure_class = credential_problem` (their
    credential to fix, not our outage).

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ConnectEmailMarketingWhatsappBody):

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
    body: ConnectEmailMarketingWhatsappBody,
    org_id: UUID | Unset = UNSET,
) -> EmailMarketingOwnSenders | Error | None:
    """Connect this organisation's own WhatsApp Business Account (Meta Embedded Signup).

     Gated on `email_marketing.manage`. WhatsApp messages go out from the customer's OWN WhatsApp
    Business Account, never Zinn®'s. The dashboard opens Meta's Embedded Signup window with
    `whatsapp_signup.app_id` and `whatsapp_signup.config_id` from `GET /v1/email-marketing/sms`, and
    sends what it returns: the one-time `code`, the `waba_id` and the `phone_number_id`. The engine
    exchanges the code for the business token, checks the phone is on that account, subscribes our app
    to it and registers the phone; nothing is stored unless every step passes. The token is kept in
    Vault and never returned. Zinn®'s own accounts are refused. Refusal:
    `CAMPAIGNS_WHATSAPP_CONNECT_FAILED` (400, or 503 when signup is not set up or Meta did not answer;
    `details[].code` is one of `not_configured`, `ids_invalid`, `not_in_good_standing` (the account is
    suspended or closed), `house_account`, `code_invalid`, `token_invalid`, `waba_not_shared`,
    `phone_not_on_waba`, `subscribe_failed`, `register_failed`, `vendor_unavailable`). Audited
    (`email_marketing.whatsapp.connect`). Instead of `code`, the customer may paste a Meta System User
    `access_token` (no app secret needed): it is checked against their phone number first, and one Meta
    rejects is refused as `token_invalid` with `details[].failure_class = credential_problem` (their
    credential to fix, not our outage).

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ConnectEmailMarketingWhatsappBody):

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
    body: ConnectEmailMarketingWhatsappBody,
    org_id: UUID | Unset = UNSET,
) -> Response[EmailMarketingOwnSenders | Error]:
    """Connect this organisation's own WhatsApp Business Account (Meta Embedded Signup).

     Gated on `email_marketing.manage`. WhatsApp messages go out from the customer's OWN WhatsApp
    Business Account, never Zinn®'s. The dashboard opens Meta's Embedded Signup window with
    `whatsapp_signup.app_id` and `whatsapp_signup.config_id` from `GET /v1/email-marketing/sms`, and
    sends what it returns: the one-time `code`, the `waba_id` and the `phone_number_id`. The engine
    exchanges the code for the business token, checks the phone is on that account, subscribes our app
    to it and registers the phone; nothing is stored unless every step passes. The token is kept in
    Vault and never returned. Zinn®'s own accounts are refused. Refusal:
    `CAMPAIGNS_WHATSAPP_CONNECT_FAILED` (400, or 503 when signup is not set up or Meta did not answer;
    `details[].code` is one of `not_configured`, `ids_invalid`, `not_in_good_standing` (the account is
    suspended or closed), `house_account`, `code_invalid`, `token_invalid`, `waba_not_shared`,
    `phone_not_on_waba`, `subscribe_failed`, `register_failed`, `vendor_unavailable`). Audited
    (`email_marketing.whatsapp.connect`). Instead of `code`, the customer may paste a Meta System User
    `access_token` (no app secret needed): it is checked against their phone number first, and one Meta
    rejects is refused as `token_invalid` with `details[].failure_class = credential_problem` (their
    credential to fix, not our outage).

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ConnectEmailMarketingWhatsappBody):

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
    body: ConnectEmailMarketingWhatsappBody,
    org_id: UUID | Unset = UNSET,
) -> EmailMarketingOwnSenders | Error | None:
    """Connect this organisation's own WhatsApp Business Account (Meta Embedded Signup).

     Gated on `email_marketing.manage`. WhatsApp messages go out from the customer's OWN WhatsApp
    Business Account, never Zinn®'s. The dashboard opens Meta's Embedded Signup window with
    `whatsapp_signup.app_id` and `whatsapp_signup.config_id` from `GET /v1/email-marketing/sms`, and
    sends what it returns: the one-time `code`, the `waba_id` and the `phone_number_id`. The engine
    exchanges the code for the business token, checks the phone is on that account, subscribes our app
    to it and registers the phone; nothing is stored unless every step passes. The token is kept in
    Vault and never returned. Zinn®'s own accounts are refused. Refusal:
    `CAMPAIGNS_WHATSAPP_CONNECT_FAILED` (400, or 503 when signup is not set up or Meta did not answer;
    `details[].code` is one of `not_configured`, `ids_invalid`, `not_in_good_standing` (the account is
    suspended or closed), `house_account`, `code_invalid`, `token_invalid`, `waba_not_shared`,
    `phone_not_on_waba`, `subscribe_failed`, `register_failed`, `vendor_unavailable`). Audited
    (`email_marketing.whatsapp.connect`). Instead of `code`, the customer may paste a Meta System User
    `access_token` (no app secret needed): it is checked against their phone number first, and one Meta
    rejects is refused as `token_invalid` with `details[].failure_class = credential_problem` (their
    credential to fix, not our outage).

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ConnectEmailMarketingWhatsappBody):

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
