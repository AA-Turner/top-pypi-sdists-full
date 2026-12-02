import datetime
from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.export_xero_kind import ExportXeroKind
from ...types import UNSET, Response


def _get_kwargs(
    *,
    kind: ExportXeroKind,
    from_: datetime.date,
    to: datetime.date,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_kind = kind.value
    params["kind"] = json_kind

    json_from_ = from_.isoformat()
    params["from"] = json_from_

    json_to = to.isoformat()
    params["to"] = json_to

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/accounting/xero",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | str | None:
    if response.status_code == 200:
        response_200 = response.text
        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | str]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    kind: ExportXeroKind,
    from_: datetime.date,
    to: datetime.date,
) -> Response[Error | str]:
    """Download a Xero / QuickBooks import file (staff).

     docs/76 §3, docs/313. **Four separate files**, selected by `kind`, because Xero takes them as
    separate imports and conflating them produces a file that imports **cleanly and wrongly** — the
    worst available outcome.

    `invoices` — sales invoices, one row per line, posted to the configured revenue account.
    `credit_notes` — ⛔ a **separate** Xero import with **positive** amounts, not negative invoices.
    `fees` — ⛔ gateway fees are an **expense** and cannot be an invoice line at all, so they export as
    Spend Money bank transactions. `crypto_settlements` — the fiat value at the tax point less what
    actually settled, posted to the crypto variance account. ⛔ Its own file because it is imported
    against a **different bank account** — our own crypto clearing account, never the one a separate
    application already syncs into — and one file per bank account is the only mechanism a CSV import
    has for keeping those apart.

    ⚖️ **Crypto sales are NOT excluded.** The owner reversed that on 2026-08-30 — *"include crypto in
    every place just like a normal sale"* — so `X-Zinn-Excluded-Crypto` no longer exists. ⛔ It must not
    be re-added: a header reporting `0` for ever asserts that a filter ran, and a caller would keep
    checking a number that cannot move.

    ⛔ **A null gateway fee is omitted, never exported as zero**: null means the gateway never told us,
    which is a different fact from a fee of nothing. The same rule governs a settlement whose fiat
    outcome is unknown — it produces no variance row rather than a row booking the whole sale as a loss.

    Args:
        kind (ExportXeroKind):
        from_ (datetime.date):
        to (datetime.date):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | str]
    """

    kwargs = _get_kwargs(
        kind=kind,
        from_=from_,
        to=to,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    kind: ExportXeroKind,
    from_: datetime.date,
    to: datetime.date,
) -> Error | str | None:
    """Download a Xero / QuickBooks import file (staff).

     docs/76 §3, docs/313. **Four separate files**, selected by `kind`, because Xero takes them as
    separate imports and conflating them produces a file that imports **cleanly and wrongly** — the
    worst available outcome.

    `invoices` — sales invoices, one row per line, posted to the configured revenue account.
    `credit_notes` — ⛔ a **separate** Xero import with **positive** amounts, not negative invoices.
    `fees` — ⛔ gateway fees are an **expense** and cannot be an invoice line at all, so they export as
    Spend Money bank transactions. `crypto_settlements` — the fiat value at the tax point less what
    actually settled, posted to the crypto variance account. ⛔ Its own file because it is imported
    against a **different bank account** — our own crypto clearing account, never the one a separate
    application already syncs into — and one file per bank account is the only mechanism a CSV import
    has for keeping those apart.

    ⚖️ **Crypto sales are NOT excluded.** The owner reversed that on 2026-08-30 — *"include crypto in
    every place just like a normal sale"* — so `X-Zinn-Excluded-Crypto` no longer exists. ⛔ It must not
    be re-added: a header reporting `0` for ever asserts that a filter ran, and a caller would keep
    checking a number that cannot move.

    ⛔ **A null gateway fee is omitted, never exported as zero**: null means the gateway never told us,
    which is a different fact from a fee of nothing. The same rule governs a settlement whose fiat
    outcome is unknown — it produces no variance row rather than a row booking the whole sale as a loss.

    Args:
        kind (ExportXeroKind):
        from_ (datetime.date):
        to (datetime.date):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | str
    """

    return sync_detailed(
        client=client,
        kind=kind,
        from_=from_,
        to=to,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    kind: ExportXeroKind,
    from_: datetime.date,
    to: datetime.date,
) -> Response[Error | str]:
    """Download a Xero / QuickBooks import file (staff).

     docs/76 §3, docs/313. **Four separate files**, selected by `kind`, because Xero takes them as
    separate imports and conflating them produces a file that imports **cleanly and wrongly** — the
    worst available outcome.

    `invoices` — sales invoices, one row per line, posted to the configured revenue account.
    `credit_notes` — ⛔ a **separate** Xero import with **positive** amounts, not negative invoices.
    `fees` — ⛔ gateway fees are an **expense** and cannot be an invoice line at all, so they export as
    Spend Money bank transactions. `crypto_settlements` — the fiat value at the tax point less what
    actually settled, posted to the crypto variance account. ⛔ Its own file because it is imported
    against a **different bank account** — our own crypto clearing account, never the one a separate
    application already syncs into — and one file per bank account is the only mechanism a CSV import
    has for keeping those apart.

    ⚖️ **Crypto sales are NOT excluded.** The owner reversed that on 2026-08-30 — *"include crypto in
    every place just like a normal sale"* — so `X-Zinn-Excluded-Crypto` no longer exists. ⛔ It must not
    be re-added: a header reporting `0` for ever asserts that a filter ran, and a caller would keep
    checking a number that cannot move.

    ⛔ **A null gateway fee is omitted, never exported as zero**: null means the gateway never told us,
    which is a different fact from a fee of nothing. The same rule governs a settlement whose fiat
    outcome is unknown — it produces no variance row rather than a row booking the whole sale as a loss.

    Args:
        kind (ExportXeroKind):
        from_ (datetime.date):
        to (datetime.date):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | str]
    """

    kwargs = _get_kwargs(
        kind=kind,
        from_=from_,
        to=to,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    kind: ExportXeroKind,
    from_: datetime.date,
    to: datetime.date,
) -> Error | str | None:
    """Download a Xero / QuickBooks import file (staff).

     docs/76 §3, docs/313. **Four separate files**, selected by `kind`, because Xero takes them as
    separate imports and conflating them produces a file that imports **cleanly and wrongly** — the
    worst available outcome.

    `invoices` — sales invoices, one row per line, posted to the configured revenue account.
    `credit_notes` — ⛔ a **separate** Xero import with **positive** amounts, not negative invoices.
    `fees` — ⛔ gateway fees are an **expense** and cannot be an invoice line at all, so they export as
    Spend Money bank transactions. `crypto_settlements` — the fiat value at the tax point less what
    actually settled, posted to the crypto variance account. ⛔ Its own file because it is imported
    against a **different bank account** — our own crypto clearing account, never the one a separate
    application already syncs into — and one file per bank account is the only mechanism a CSV import
    has for keeping those apart.

    ⚖️ **Crypto sales are NOT excluded.** The owner reversed that on 2026-08-30 — *"include crypto in
    every place just like a normal sale"* — so `X-Zinn-Excluded-Crypto` no longer exists. ⛔ It must not
    be re-added: a header reporting `0` for ever asserts that a filter ran, and a caller would keep
    checking a number that cannot move.

    ⛔ **A null gateway fee is omitted, never exported as zero**: null means the gateway never told us,
    which is a different fact from a fee of nothing. The same rule governs a settlement whose fiat
    outcome is unknown — it produces no variance row rather than a row booking the whole sale as a loss.

    Args:
        kind (ExportXeroKind):
        from_ (datetime.date):
        to (datetime.date):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | str
    """

    return (
        await asyncio_detailed(
            client=client,
            kind=kind,
            from_=from_,
            to=to,
        )
    ).parsed
