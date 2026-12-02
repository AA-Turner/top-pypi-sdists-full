from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.invoice_document_link import InvoiceDocumentLink
from ...types import UNSET, Response, Unset


def _get_kwargs(
    invoice_id: UUID,
    *,
    locale: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["locale"] = locale

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/invoices/{invoice_id}/pdf".format(
            invoice_id=quote(str(invoice_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | InvoiceDocumentLink | None:
    if response.status_code == 200:
        response_200 = InvoiceDocumentLink.from_dict(response.json())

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

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | InvoiceDocumentLink]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    invoice_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> Response[Error | InvoiceDocumentLink]:
    """Download the invoice or credit note as a PDF, in a chosen language.

     The rendered legal document (#708, `docs/34` §4.2) — server-side HTML→PDF, in all 58 locales
    including RTL, with embedded fonts covering Latin, Greek, Cyrillic, CJK, Arabic and Hebrew.

    Rendered from the invoice's **immutable snapshot**, never from live data: a customer who has since
    moved still sees the address that was on the document, because a re-render that updated it would be
    a different legal document under the same number. That is also what makes the render deterministic
    and the cache disposable.

    ⭐ **Labels translate; numbers, tax wording and the document identity do not.** The invoice number,
    the amounts and the dates keep their canonical form, and the **English document is the authoritative
    original** — a translated rendering is a copy of the same numbered document for the customer's
    convenience and says so in its footer.

    Answers a short-lived signed URL rather than the bytes, so a multi-megabyte document never transits
    the engine twice. ⛔ When no document bucket is configured in an environment the response is the
    **PDF itself** (`application/pdf`) rather than a refusal: the cache is an optimisation, and a
    customer must not be unable to download their own invoice because a bucket is missing.

    Args:
        invoice_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | InvoiceDocumentLink]
    """

    kwargs = _get_kwargs(
        invoice_id=invoice_id,
        locale=locale,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    invoice_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> Error | InvoiceDocumentLink | None:
    """Download the invoice or credit note as a PDF, in a chosen language.

     The rendered legal document (#708, `docs/34` §4.2) — server-side HTML→PDF, in all 58 locales
    including RTL, with embedded fonts covering Latin, Greek, Cyrillic, CJK, Arabic and Hebrew.

    Rendered from the invoice's **immutable snapshot**, never from live data: a customer who has since
    moved still sees the address that was on the document, because a re-render that updated it would be
    a different legal document under the same number. That is also what makes the render deterministic
    and the cache disposable.

    ⭐ **Labels translate; numbers, tax wording and the document identity do not.** The invoice number,
    the amounts and the dates keep their canonical form, and the **English document is the authoritative
    original** — a translated rendering is a copy of the same numbered document for the customer's
    convenience and says so in its footer.

    Answers a short-lived signed URL rather than the bytes, so a multi-megabyte document never transits
    the engine twice. ⛔ When no document bucket is configured in an environment the response is the
    **PDF itself** (`application/pdf`) rather than a refusal: the cache is an optimisation, and a
    customer must not be unable to download their own invoice because a bucket is missing.

    Args:
        invoice_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | InvoiceDocumentLink
    """

    return sync_detailed(
        invoice_id=invoice_id,
        client=client,
        locale=locale,
    ).parsed


async def asyncio_detailed(
    invoice_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> Response[Error | InvoiceDocumentLink]:
    """Download the invoice or credit note as a PDF, in a chosen language.

     The rendered legal document (#708, `docs/34` §4.2) — server-side HTML→PDF, in all 58 locales
    including RTL, with embedded fonts covering Latin, Greek, Cyrillic, CJK, Arabic and Hebrew.

    Rendered from the invoice's **immutable snapshot**, never from live data: a customer who has since
    moved still sees the address that was on the document, because a re-render that updated it would be
    a different legal document under the same number. That is also what makes the render deterministic
    and the cache disposable.

    ⭐ **Labels translate; numbers, tax wording and the document identity do not.** The invoice number,
    the amounts and the dates keep their canonical form, and the **English document is the authoritative
    original** — a translated rendering is a copy of the same numbered document for the customer's
    convenience and says so in its footer.

    Answers a short-lived signed URL rather than the bytes, so a multi-megabyte document never transits
    the engine twice. ⛔ When no document bucket is configured in an environment the response is the
    **PDF itself** (`application/pdf`) rather than a refusal: the cache is an optimisation, and a
    customer must not be unable to download their own invoice because a bucket is missing.

    Args:
        invoice_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | InvoiceDocumentLink]
    """

    kwargs = _get_kwargs(
        invoice_id=invoice_id,
        locale=locale,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    invoice_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> Error | InvoiceDocumentLink | None:
    """Download the invoice or credit note as a PDF, in a chosen language.

     The rendered legal document (#708, `docs/34` §4.2) — server-side HTML→PDF, in all 58 locales
    including RTL, with embedded fonts covering Latin, Greek, Cyrillic, CJK, Arabic and Hebrew.

    Rendered from the invoice's **immutable snapshot**, never from live data: a customer who has since
    moved still sees the address that was on the document, because a re-render that updated it would be
    a different legal document under the same number. That is also what makes the render deterministic
    and the cache disposable.

    ⭐ **Labels translate; numbers, tax wording and the document identity do not.** The invoice number,
    the amounts and the dates keep their canonical form, and the **English document is the authoritative
    original** — a translated rendering is a copy of the same numbered document for the customer's
    convenience and says so in its footer.

    Answers a short-lived signed URL rather than the bytes, so a multi-megabyte document never transits
    the engine twice. ⛔ When no document bucket is configured in an environment the response is the
    **PDF itself** (`application/pdf`) rather than a refusal: the cache is an optimisation, and a
    customer must not be unable to download their own invoice because a bucket is missing.

    Args:
        invoice_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | InvoiceDocumentLink
    """

    return (
        await asyncio_detailed(
            invoice_id=invoice_id,
            client=client,
            locale=locale,
        )
    ).parsed
