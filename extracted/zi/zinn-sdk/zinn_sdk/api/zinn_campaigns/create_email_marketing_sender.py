from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.email_marketing_sender import EmailMarketingSender
from ...models.email_marketing_sender_create import EmailMarketingSenderCreate
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: EmailMarketingSenderCreate,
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
        "url": "/v1/email-marketing/senders",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> EmailMarketingSender | Error | None:
    if response.status_code == 201:
        response_201 = EmailMarketingSender.from_dict(response.json())

        return response_201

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
) -> Response[EmailMarketingSender | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: EmailMarketingSenderCreate,
    org_id: UUID | Unset = UNSET,
) -> Response[EmailMarketingSender | Error]:
    """Connect a campaign sender (Zinn® sending, a sending service, a mailbox, or your own SMTP).

     Gated on `email_marketing.manage`. Pick a `provider` from `listEmailMarketingSenderProviders`
    (SendGrid, Postmark, SES, Gmail, Microsoft 365 …) and send the fields it lists; API keys are kept in
    the secret store, never returned. Otherwise `kind` is `pool` (Zinn® sending through our marketing
    pool: send `name` and `from_address` only; the response carries `dkim_record`, the TXT record the
    From domain publishes, and verifying checks that it is live) or `smtp` (Amazon SES, Resend and
    Mailgun work through their SMTP interfaces); other kinds are refused until their adapter ships.
    `pool` is refused (`refusal.campaigns.poolWhiteLabel`) for a white-labelled organisation, which
    sends through its own server only. An SMTP password goes to the secret store and is never returned.
    The connection starts `unverified`; call the verify endpoint to prove it. `409` when the
    organisation already has a connection with that name.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (EmailMarketingSenderCreate): Send `provider` (a `sender-providers` slug) and the
            fields its catalogue row lists in `fields`; the row decides `kind`, and a mailbox
            provider's SMTP host, port and TLS come from the row. Without `provider`, `kind` is `pool`
            (name and from address only) or `smtp` (`host`, `username` and `password` required). A
            missing or malformed field for the chosen provider is refused by name
            (`refusal.campaigns.providerField`). Every secret (`password`, `api_key`, `api_secret`,
            `access_key_id`, `secret_access_key`) goes to the secret store and is never returned;
            `region`, `domain` and `message_stream` are kept as the connection's `settings`. `kind:
            managed` (Zinn® managed delivery, docs/1052 §3.2e) needs only `name` and `from_address`:
            the From domain is created at our sending provider and its records are returned on the
            sender's `managed` object; `data_location` picks EU (held until the EU route opens) or
            Global, and defaults to the billing country's. Refused with
            `refusal.campaigns.managedNotOpen` when the line is not open to the organisation and
            `refusal.campaigns.managedDataLocation` for any other location.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingSender | Error]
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
    body: EmailMarketingSenderCreate,
    org_id: UUID | Unset = UNSET,
) -> EmailMarketingSender | Error | None:
    """Connect a campaign sender (Zinn® sending, a sending service, a mailbox, or your own SMTP).

     Gated on `email_marketing.manage`. Pick a `provider` from `listEmailMarketingSenderProviders`
    (SendGrid, Postmark, SES, Gmail, Microsoft 365 …) and send the fields it lists; API keys are kept in
    the secret store, never returned. Otherwise `kind` is `pool` (Zinn® sending through our marketing
    pool: send `name` and `from_address` only; the response carries `dkim_record`, the TXT record the
    From domain publishes, and verifying checks that it is live) or `smtp` (Amazon SES, Resend and
    Mailgun work through their SMTP interfaces); other kinds are refused until their adapter ships.
    `pool` is refused (`refusal.campaigns.poolWhiteLabel`) for a white-labelled organisation, which
    sends through its own server only. An SMTP password goes to the secret store and is never returned.
    The connection starts `unverified`; call the verify endpoint to prove it. `409` when the
    organisation already has a connection with that name.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (EmailMarketingSenderCreate): Send `provider` (a `sender-providers` slug) and the
            fields its catalogue row lists in `fields`; the row decides `kind`, and a mailbox
            provider's SMTP host, port and TLS come from the row. Without `provider`, `kind` is `pool`
            (name and from address only) or `smtp` (`host`, `username` and `password` required). A
            missing or malformed field for the chosen provider is refused by name
            (`refusal.campaigns.providerField`). Every secret (`password`, `api_key`, `api_secret`,
            `access_key_id`, `secret_access_key`) goes to the secret store and is never returned;
            `region`, `domain` and `message_stream` are kept as the connection's `settings`. `kind:
            managed` (Zinn® managed delivery, docs/1052 §3.2e) needs only `name` and `from_address`:
            the From domain is created at our sending provider and its records are returned on the
            sender's `managed` object; `data_location` picks EU (held until the EU route opens) or
            Global, and defaults to the billing country's. Refused with
            `refusal.campaigns.managedNotOpen` when the line is not open to the organisation and
            `refusal.campaigns.managedDataLocation` for any other location.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingSender | Error
    """

    return sync_detailed(
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: EmailMarketingSenderCreate,
    org_id: UUID | Unset = UNSET,
) -> Response[EmailMarketingSender | Error]:
    """Connect a campaign sender (Zinn® sending, a sending service, a mailbox, or your own SMTP).

     Gated on `email_marketing.manage`. Pick a `provider` from `listEmailMarketingSenderProviders`
    (SendGrid, Postmark, SES, Gmail, Microsoft 365 …) and send the fields it lists; API keys are kept in
    the secret store, never returned. Otherwise `kind` is `pool` (Zinn® sending through our marketing
    pool: send `name` and `from_address` only; the response carries `dkim_record`, the TXT record the
    From domain publishes, and verifying checks that it is live) or `smtp` (Amazon SES, Resend and
    Mailgun work through their SMTP interfaces); other kinds are refused until their adapter ships.
    `pool` is refused (`refusal.campaigns.poolWhiteLabel`) for a white-labelled organisation, which
    sends through its own server only. An SMTP password goes to the secret store and is never returned.
    The connection starts `unverified`; call the verify endpoint to prove it. `409` when the
    organisation already has a connection with that name.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (EmailMarketingSenderCreate): Send `provider` (a `sender-providers` slug) and the
            fields its catalogue row lists in `fields`; the row decides `kind`, and a mailbox
            provider's SMTP host, port and TLS come from the row. Without `provider`, `kind` is `pool`
            (name and from address only) or `smtp` (`host`, `username` and `password` required). A
            missing or malformed field for the chosen provider is refused by name
            (`refusal.campaigns.providerField`). Every secret (`password`, `api_key`, `api_secret`,
            `access_key_id`, `secret_access_key`) goes to the secret store and is never returned;
            `region`, `domain` and `message_stream` are kept as the connection's `settings`. `kind:
            managed` (Zinn® managed delivery, docs/1052 §3.2e) needs only `name` and `from_address`:
            the From domain is created at our sending provider and its records are returned on the
            sender's `managed` object; `data_location` picks EU (held until the EU route opens) or
            Global, and defaults to the billing country's. Refused with
            `refusal.campaigns.managedNotOpen` when the line is not open to the organisation and
            `refusal.campaigns.managedDataLocation` for any other location.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingSender | Error]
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
    body: EmailMarketingSenderCreate,
    org_id: UUID | Unset = UNSET,
) -> EmailMarketingSender | Error | None:
    """Connect a campaign sender (Zinn® sending, a sending service, a mailbox, or your own SMTP).

     Gated on `email_marketing.manage`. Pick a `provider` from `listEmailMarketingSenderProviders`
    (SendGrid, Postmark, SES, Gmail, Microsoft 365 …) and send the fields it lists; API keys are kept in
    the secret store, never returned. Otherwise `kind` is `pool` (Zinn® sending through our marketing
    pool: send `name` and `from_address` only; the response carries `dkim_record`, the TXT record the
    From domain publishes, and verifying checks that it is live) or `smtp` (Amazon SES, Resend and
    Mailgun work through their SMTP interfaces); other kinds are refused until their adapter ships.
    `pool` is refused (`refusal.campaigns.poolWhiteLabel`) for a white-labelled organisation, which
    sends through its own server only. An SMTP password goes to the secret store and is never returned.
    The connection starts `unverified`; call the verify endpoint to prove it. `409` when the
    organisation already has a connection with that name.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (EmailMarketingSenderCreate): Send `provider` (a `sender-providers` slug) and the
            fields its catalogue row lists in `fields`; the row decides `kind`, and a mailbox
            provider's SMTP host, port and TLS come from the row. Without `provider`, `kind` is `pool`
            (name and from address only) or `smtp` (`host`, `username` and `password` required). A
            missing or malformed field for the chosen provider is refused by name
            (`refusal.campaigns.providerField`). Every secret (`password`, `api_key`, `api_secret`,
            `access_key_id`, `secret_access_key`) goes to the secret store and is never returned;
            `region`, `domain` and `message_stream` are kept as the connection's `settings`. `kind:
            managed` (Zinn® managed delivery, docs/1052 §3.2e) needs only `name` and `from_address`:
            the From domain is created at our sending provider and its records are returned on the
            sender's `managed` object; `data_location` picks EU (held until the EU route opens) or
            Global, and defaults to the billing country's. Refused with
            `refusal.campaigns.managedNotOpen` when the line is not open to the organisation and
            `refusal.campaigns.managedDataLocation` for any other location.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingSender | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
