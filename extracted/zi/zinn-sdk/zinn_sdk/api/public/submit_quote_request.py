from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.quote_request_accepted import QuoteRequestAccepted
from ...models.quote_request_input import QuoteRequestInput
from ...models.submit_quote_request_files_body import SubmitQuoteRequestFilesBody
from ...types import UNSET, Response


def _get_kwargs(
    *,
    body: QuoteRequestInput | SubmitQuoteRequestFilesBody | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/public/quotes",
    }

    if isinstance(body, QuoteRequestInput):
        _kwargs["json"] = body.to_dict()

        headers["Content-Type"] = "application/json"
    if isinstance(body, SubmitQuoteRequestFilesBody):
        _kwargs["files"] = body.to_multipart()

        headers["Content-Type"] = "multipart/form-data; boundary=+++"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | QuoteRequestAccepted | None:
    if response.status_code == 201:
        response_201 = QuoteRequestAccepted.from_dict(response.json())

        return response_201

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | QuoteRequestAccepted]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: QuoteRequestInput | SubmitQuoteRequestFilesBody | Unset = UNSET,
) -> Response[Error | QuoteRequestAccepted]:
    """Ask us to price a project, or send us a message — no account.

     One endpoint for every public form (W43-83): `kind: quote` (the default) asks us to price a project
    and requires `project_type`; `kind: contact` is the contact form and requires `topic`. Both land in
    the one staff log (`listQuoteRequests`), are copied to the office inbox, and confirm to the sender
    in their own language.

    **Anonymous** — no credential, no tenant, and the only route into paid development work (development
    services are quote-only, owner ruling 2026-09-11).

    Three spam controls fire in order: a fail-closed per-IP and global budget charged **before the body
    is parsed**, a honeypot field, then Cloudflare Turnstile. The cheapest first, and the one that makes
    a vendor call last — so a flood cannot turn our anti-abuse check into an outbound traffic amplifier.

    An unsolicited sales pitch (link selling, guest posts, outsourced development, lead generation, an
    offer to acquire our business or partner with us, or a sender already held as one) is refused with
    `422` and the refusal key `refusal.publicQuote.salesPitchNotWelcome` (owner, 2026-11-04). The row is
    kept under the staff Spam view with its Release button (`POST /v1/admin/quotes/{id}/not-spam`); no
    one is mailed and its attachments are not stored. A message that reads like a customer asking about
    our service (hosting their own sites, a price, a migration) is never refused. A message in any
    language is judged: one that is not English is read in English first by the support translator
    (failing open when no translator answers).

    ⛔ `multipart/form-data` accepts attachments (a brief, a spec, a screenshot of the error). They are
    magic-byte verified against an allow-list and are **not servable to anybody** until a malware scan
    returns clean.

    ⛔⛔ An attachment refused after the enquiry is written does **not** fail the request. The reply is
    still `201` with `attachments_refused` set: throwing away a description somebody spent ten minutes
    on because a file was the wrong type loses the customer and reads, to them, as the form being
    broken.

    Args:
        body (QuoteRequestInput): One enquiry from a stranger — a job they want priced (`kind:
            quote`) or a message (`kind: contact`). ⛔ `project_type` is required for a quote and
            `topic` for a contact message; the engine refuses either one missing with a `422` naming
            the field.
        body (SubmitQuoteRequestFilesBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | QuoteRequestAccepted]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: QuoteRequestInput | SubmitQuoteRequestFilesBody | Unset = UNSET,
) -> Error | QuoteRequestAccepted | None:
    """Ask us to price a project, or send us a message — no account.

     One endpoint for every public form (W43-83): `kind: quote` (the default) asks us to price a project
    and requires `project_type`; `kind: contact` is the contact form and requires `topic`. Both land in
    the one staff log (`listQuoteRequests`), are copied to the office inbox, and confirm to the sender
    in their own language.

    **Anonymous** — no credential, no tenant, and the only route into paid development work (development
    services are quote-only, owner ruling 2026-09-11).

    Three spam controls fire in order: a fail-closed per-IP and global budget charged **before the body
    is parsed**, a honeypot field, then Cloudflare Turnstile. The cheapest first, and the one that makes
    a vendor call last — so a flood cannot turn our anti-abuse check into an outbound traffic amplifier.

    An unsolicited sales pitch (link selling, guest posts, outsourced development, lead generation, an
    offer to acquire our business or partner with us, or a sender already held as one) is refused with
    `422` and the refusal key `refusal.publicQuote.salesPitchNotWelcome` (owner, 2026-11-04). The row is
    kept under the staff Spam view with its Release button (`POST /v1/admin/quotes/{id}/not-spam`); no
    one is mailed and its attachments are not stored. A message that reads like a customer asking about
    our service (hosting their own sites, a price, a migration) is never refused. A message in any
    language is judged: one that is not English is read in English first by the support translator
    (failing open when no translator answers).

    ⛔ `multipart/form-data` accepts attachments (a brief, a spec, a screenshot of the error). They are
    magic-byte verified against an allow-list and are **not servable to anybody** until a malware scan
    returns clean.

    ⛔⛔ An attachment refused after the enquiry is written does **not** fail the request. The reply is
    still `201` with `attachments_refused` set: throwing away a description somebody spent ten minutes
    on because a file was the wrong type loses the customer and reads, to them, as the form being
    broken.

    Args:
        body (QuoteRequestInput): One enquiry from a stranger — a job they want priced (`kind:
            quote`) or a message (`kind: contact`). ⛔ `project_type` is required for a quote and
            `topic` for a contact message; the engine refuses either one missing with a `422` naming
            the field.
        body (SubmitQuoteRequestFilesBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | QuoteRequestAccepted
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: QuoteRequestInput | SubmitQuoteRequestFilesBody | Unset = UNSET,
) -> Response[Error | QuoteRequestAccepted]:
    """Ask us to price a project, or send us a message — no account.

     One endpoint for every public form (W43-83): `kind: quote` (the default) asks us to price a project
    and requires `project_type`; `kind: contact` is the contact form and requires `topic`. Both land in
    the one staff log (`listQuoteRequests`), are copied to the office inbox, and confirm to the sender
    in their own language.

    **Anonymous** — no credential, no tenant, and the only route into paid development work (development
    services are quote-only, owner ruling 2026-09-11).

    Three spam controls fire in order: a fail-closed per-IP and global budget charged **before the body
    is parsed**, a honeypot field, then Cloudflare Turnstile. The cheapest first, and the one that makes
    a vendor call last — so a flood cannot turn our anti-abuse check into an outbound traffic amplifier.

    An unsolicited sales pitch (link selling, guest posts, outsourced development, lead generation, an
    offer to acquire our business or partner with us, or a sender already held as one) is refused with
    `422` and the refusal key `refusal.publicQuote.salesPitchNotWelcome` (owner, 2026-11-04). The row is
    kept under the staff Spam view with its Release button (`POST /v1/admin/quotes/{id}/not-spam`); no
    one is mailed and its attachments are not stored. A message that reads like a customer asking about
    our service (hosting their own sites, a price, a migration) is never refused. A message in any
    language is judged: one that is not English is read in English first by the support translator
    (failing open when no translator answers).

    ⛔ `multipart/form-data` accepts attachments (a brief, a spec, a screenshot of the error). They are
    magic-byte verified against an allow-list and are **not servable to anybody** until a malware scan
    returns clean.

    ⛔⛔ An attachment refused after the enquiry is written does **not** fail the request. The reply is
    still `201` with `attachments_refused` set: throwing away a description somebody spent ten minutes
    on because a file was the wrong type loses the customer and reads, to them, as the form being
    broken.

    Args:
        body (QuoteRequestInput): One enquiry from a stranger — a job they want priced (`kind:
            quote`) or a message (`kind: contact`). ⛔ `project_type` is required for a quote and
            `topic` for a contact message; the engine refuses either one missing with a `422` naming
            the field.
        body (SubmitQuoteRequestFilesBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | QuoteRequestAccepted]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: QuoteRequestInput | SubmitQuoteRequestFilesBody | Unset = UNSET,
) -> Error | QuoteRequestAccepted | None:
    """Ask us to price a project, or send us a message — no account.

     One endpoint for every public form (W43-83): `kind: quote` (the default) asks us to price a project
    and requires `project_type`; `kind: contact` is the contact form and requires `topic`. Both land in
    the one staff log (`listQuoteRequests`), are copied to the office inbox, and confirm to the sender
    in their own language.

    **Anonymous** — no credential, no tenant, and the only route into paid development work (development
    services are quote-only, owner ruling 2026-09-11).

    Three spam controls fire in order: a fail-closed per-IP and global budget charged **before the body
    is parsed**, a honeypot field, then Cloudflare Turnstile. The cheapest first, and the one that makes
    a vendor call last — so a flood cannot turn our anti-abuse check into an outbound traffic amplifier.

    An unsolicited sales pitch (link selling, guest posts, outsourced development, lead generation, an
    offer to acquire our business or partner with us, or a sender already held as one) is refused with
    `422` and the refusal key `refusal.publicQuote.salesPitchNotWelcome` (owner, 2026-11-04). The row is
    kept under the staff Spam view with its Release button (`POST /v1/admin/quotes/{id}/not-spam`); no
    one is mailed and its attachments are not stored. A message that reads like a customer asking about
    our service (hosting their own sites, a price, a migration) is never refused. A message in any
    language is judged: one that is not English is read in English first by the support translator
    (failing open when no translator answers).

    ⛔ `multipart/form-data` accepts attachments (a brief, a spec, a screenshot of the error). They are
    magic-byte verified against an allow-list and are **not servable to anybody** until a malware scan
    returns clean.

    ⛔⛔ An attachment refused after the enquiry is written does **not** fail the request. The reply is
    still `201` with `attachments_refused` set: throwing away a description somebody spent ten minutes
    on because a file was the wrong type loses the customer and reads, to them, as the form being
    broken.

    Args:
        body (QuoteRequestInput): One enquiry from a stranger — a job they want priced (`kind:
            quote`) or a message (`kind: contact`). ⛔ `project_type` is required for a quote and
            `topic` for a contact message; the engine refuses either one missing with a `422` naming
            the field.
        body (SubmitQuoteRequestFilesBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | QuoteRequestAccepted
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
