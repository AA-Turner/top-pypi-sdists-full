from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.wholesale_statement_run import WholesaleStatementRun
from ...models.wholesale_statement_run_result import WholesaleStatementRunResult
from ...types import Response


def _get_kwargs(
    program_id: UUID,
    *,
    body: WholesaleStatementRun,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/reseller/programs/{program_id}/statements".format(
            program_id=quote(str(program_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | WholesaleStatementRunResult | None:
    if response.status_code == 201:
        response_201 = WholesaleStatementRunResult.from_dict(response.json())

        return response_201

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | WholesaleStatementRunResult]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    program_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: WholesaleStatementRun,
) -> Response[Error | WholesaleStatementRunResult]:
    """Build a reseller's wholesale statement for a period (staff).

     The manual trigger for the same builder the monthly run uses, so an operator can see a bill before
    it is raised. Idempotent per (org, period, currency); refused with 422 on a period already issued,
    because a billed period is corrected with a credit note and never by rewriting the statement it was
    billed from. Requires staff `reseller.wholesale.manage`.

    Args:
        program_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (WholesaleStatementRun):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | WholesaleStatementRunResult]
    """

    kwargs = _get_kwargs(
        program_id=program_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    program_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: WholesaleStatementRun,
) -> Error | WholesaleStatementRunResult | None:
    """Build a reseller's wholesale statement for a period (staff).

     The manual trigger for the same builder the monthly run uses, so an operator can see a bill before
    it is raised. Idempotent per (org, period, currency); refused with 422 on a period already issued,
    because a billed period is corrected with a credit note and never by rewriting the statement it was
    billed from. Requires staff `reseller.wholesale.manage`.

    Args:
        program_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (WholesaleStatementRun):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | WholesaleStatementRunResult
    """

    return sync_detailed(
        program_id=program_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    program_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: WholesaleStatementRun,
) -> Response[Error | WholesaleStatementRunResult]:
    """Build a reseller's wholesale statement for a period (staff).

     The manual trigger for the same builder the monthly run uses, so an operator can see a bill before
    it is raised. Idempotent per (org, period, currency); refused with 422 on a period already issued,
    because a billed period is corrected with a credit note and never by rewriting the statement it was
    billed from. Requires staff `reseller.wholesale.manage`.

    Args:
        program_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (WholesaleStatementRun):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | WholesaleStatementRunResult]
    """

    kwargs = _get_kwargs(
        program_id=program_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    program_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: WholesaleStatementRun,
) -> Error | WholesaleStatementRunResult | None:
    """Build a reseller's wholesale statement for a period (staff).

     The manual trigger for the same builder the monthly run uses, so an operator can see a bill before
    it is raised. Idempotent per (org, period, currency); refused with 422 on a period already issued,
    because a billed period is corrected with a credit note and never by rewriting the statement it was
    billed from. Requires staff `reseller.wholesale.manage`.

    Args:
        program_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (WholesaleStatementRun):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | WholesaleStatementRunResult
    """

    return (
        await asyncio_detailed(
            program_id=program_id,
            client=client,
            body=body,
        )
    ).parsed
