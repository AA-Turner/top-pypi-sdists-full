from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.run_site_database_query_body import RunSiteDatabaseQueryBody
from ...models.site_database_query_result import SiteDatabaseQueryResult
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: RunSiteDatabaseQueryBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/database/query".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteDatabaseQueryResult | None:
    if response.status_code == 200:
        response_200 = SiteDatabaseQueryResult.from_dict(response.json())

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
) -> Response[Error | SiteDatabaseQueryResult]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: RunSiteDatabaseQueryBody,
) -> Response[Error | SiteDatabaseQueryResult]:
    """Run one guarded SQL statement against the site's WordPress database.

     One statement, checked before anything reaches the site: a verb allow-list (reads `SELECT`, `SHOW`,
    `DESCRIBE`, `EXPLAIN`, `WITH`; writes `INSERT`, `UPDATE`, `DELETE`, `REPLACE` only with
    `allow_write`), no comments, no `INTO OUTFILE`/`LOAD_FILE`, no deliberate delays, and a `WHERE`
    clause on every `UPDATE`/`DELETE`. Schema changes and privileges are never run. Anything else
    answers `422` naming the rule.

    ⛔ Reads run inside `START TRANSACTION READ ONLY`, so the database itself refuses a write the check
    missed. A write runs in a transaction that is **rolled back** when it touches more rows than the
    limit, and always when `dry_run` is set — that is the preview: it answers how many rows the write
    *would* change.

    ⛔ `200` with `ok: false` when MySQL refuses the statement (its own diagnosis). The audit row records
    the verb and row counts — never the statement or its result. Requires `sites.view` and
    `sites.panel_access`. Fleet WordPress sites only.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (RunSiteDatabaseQueryBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteDatabaseQueryResult]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: RunSiteDatabaseQueryBody,
) -> Error | SiteDatabaseQueryResult | None:
    """Run one guarded SQL statement against the site's WordPress database.

     One statement, checked before anything reaches the site: a verb allow-list (reads `SELECT`, `SHOW`,
    `DESCRIBE`, `EXPLAIN`, `WITH`; writes `INSERT`, `UPDATE`, `DELETE`, `REPLACE` only with
    `allow_write`), no comments, no `INTO OUTFILE`/`LOAD_FILE`, no deliberate delays, and a `WHERE`
    clause on every `UPDATE`/`DELETE`. Schema changes and privileges are never run. Anything else
    answers `422` naming the rule.

    ⛔ Reads run inside `START TRANSACTION READ ONLY`, so the database itself refuses a write the check
    missed. A write runs in a transaction that is **rolled back** when it touches more rows than the
    limit, and always when `dry_run` is set — that is the preview: it answers how many rows the write
    *would* change.

    ⛔ `200` with `ok: false` when MySQL refuses the statement (its own diagnosis). The audit row records
    the verb and row counts — never the statement or its result. Requires `sites.view` and
    `sites.panel_access`. Fleet WordPress sites only.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (RunSiteDatabaseQueryBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteDatabaseQueryResult
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: RunSiteDatabaseQueryBody,
) -> Response[Error | SiteDatabaseQueryResult]:
    """Run one guarded SQL statement against the site's WordPress database.

     One statement, checked before anything reaches the site: a verb allow-list (reads `SELECT`, `SHOW`,
    `DESCRIBE`, `EXPLAIN`, `WITH`; writes `INSERT`, `UPDATE`, `DELETE`, `REPLACE` only with
    `allow_write`), no comments, no `INTO OUTFILE`/`LOAD_FILE`, no deliberate delays, and a `WHERE`
    clause on every `UPDATE`/`DELETE`. Schema changes and privileges are never run. Anything else
    answers `422` naming the rule.

    ⛔ Reads run inside `START TRANSACTION READ ONLY`, so the database itself refuses a write the check
    missed. A write runs in a transaction that is **rolled back** when it touches more rows than the
    limit, and always when `dry_run` is set — that is the preview: it answers how many rows the write
    *would* change.

    ⛔ `200` with `ok: false` when MySQL refuses the statement (its own diagnosis). The audit row records
    the verb and row counts — never the statement or its result. Requires `sites.view` and
    `sites.panel_access`. Fleet WordPress sites only.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (RunSiteDatabaseQueryBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteDatabaseQueryResult]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: RunSiteDatabaseQueryBody,
) -> Error | SiteDatabaseQueryResult | None:
    """Run one guarded SQL statement against the site's WordPress database.

     One statement, checked before anything reaches the site: a verb allow-list (reads `SELECT`, `SHOW`,
    `DESCRIBE`, `EXPLAIN`, `WITH`; writes `INSERT`, `UPDATE`, `DELETE`, `REPLACE` only with
    `allow_write`), no comments, no `INTO OUTFILE`/`LOAD_FILE`, no deliberate delays, and a `WHERE`
    clause on every `UPDATE`/`DELETE`. Schema changes and privileges are never run. Anything else
    answers `422` naming the rule.

    ⛔ Reads run inside `START TRANSACTION READ ONLY`, so the database itself refuses a write the check
    missed. A write runs in a transaction that is **rolled back** when it touches more rows than the
    limit, and always when `dry_run` is set — that is the preview: it answers how many rows the write
    *would* change.

    ⛔ `200` with `ok: false` when MySQL refuses the statement (its own diagnosis). The audit row records
    the verb and row counts — never the statement or its result. Requires `sites.view` and
    `sites.panel_access`. Fleet WordPress sites only.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (RunSiteDatabaseQueryBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteDatabaseQueryResult
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
