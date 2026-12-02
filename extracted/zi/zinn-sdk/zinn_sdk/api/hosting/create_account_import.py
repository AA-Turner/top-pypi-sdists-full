from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.account_import_check import AccountImportCheck
from ...models.account_import_request import AccountImportRequest
from ...models.account_import_started import AccountImportStarted
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: AccountImportRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/migrations/account-imports",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AccountImportCheck | AccountImportStarted | Error | None:
    if response.status_code == 200:
        response_200 = AccountImportCheck.from_dict(response.json())

        return response_200

    if response.status_code == 202:
        response_202 = AccountImportStarted.from_dict(response.json())

        return response_202

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AccountImportCheck | AccountImportStarted | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AccountImportRequest,
) -> Response[AccountImportCheck | AccountImportStarted | Error]:
    """Import a whole hosting account - every picked site, from one sign-in.

     P4-050. A customer leaving a cPanel host with many sites signs in once (`POST /v1/migrations/probe`
    lists the account's `sites`) and picks the sites to bring. Each pick is checked exactly as a new
    site is (the domain rules, duplicates, the organisation's own sites and the plan's remaining room,
    flagged `over_plan_limit` so the screen can offer the plan that fits). With `dry_run` nothing is
    created and the check is answered (200). Otherwise one import job is started (202) with one item per
    valid pick: each item creates its site and starts that site's own migration through the same path as
    `POST /v1/migrations`, ten at a time with no cap on how many, and one site failing never stops the
    others. The sign-in is held in the secret store, never on a row or in a response, and is destroyed
    when the job settles. Requires `hosting.import.manage` and `sites.create`; the ownership attestation
    is required once for the whole account. Name the organisation with `X-Zinn-Org` when you belong to
    more than one.

    Args:
        body (AccountImportRequest): The account's sign-in (the `MigrationCredentials` fields;
            every secret is write-only), the sites picked from it, and the attestation.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AccountImportCheck | AccountImportStarted | Error]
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
    body: AccountImportRequest,
) -> AccountImportCheck | AccountImportStarted | Error | None:
    """Import a whole hosting account - every picked site, from one sign-in.

     P4-050. A customer leaving a cPanel host with many sites signs in once (`POST /v1/migrations/probe`
    lists the account's `sites`) and picks the sites to bring. Each pick is checked exactly as a new
    site is (the domain rules, duplicates, the organisation's own sites and the plan's remaining room,
    flagged `over_plan_limit` so the screen can offer the plan that fits). With `dry_run` nothing is
    created and the check is answered (200). Otherwise one import job is started (202) with one item per
    valid pick: each item creates its site and starts that site's own migration through the same path as
    `POST /v1/migrations`, ten at a time with no cap on how many, and one site failing never stops the
    others. The sign-in is held in the secret store, never on a row or in a response, and is destroyed
    when the job settles. Requires `hosting.import.manage` and `sites.create`; the ownership attestation
    is required once for the whole account. Name the organisation with `X-Zinn-Org` when you belong to
    more than one.

    Args:
        body (AccountImportRequest): The account's sign-in (the `MigrationCredentials` fields;
            every secret is write-only), the sites picked from it, and the attestation.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AccountImportCheck | AccountImportStarted | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AccountImportRequest,
) -> Response[AccountImportCheck | AccountImportStarted | Error]:
    """Import a whole hosting account - every picked site, from one sign-in.

     P4-050. A customer leaving a cPanel host with many sites signs in once (`POST /v1/migrations/probe`
    lists the account's `sites`) and picks the sites to bring. Each pick is checked exactly as a new
    site is (the domain rules, duplicates, the organisation's own sites and the plan's remaining room,
    flagged `over_plan_limit` so the screen can offer the plan that fits). With `dry_run` nothing is
    created and the check is answered (200). Otherwise one import job is started (202) with one item per
    valid pick: each item creates its site and starts that site's own migration through the same path as
    `POST /v1/migrations`, ten at a time with no cap on how many, and one site failing never stops the
    others. The sign-in is held in the secret store, never on a row or in a response, and is destroyed
    when the job settles. Requires `hosting.import.manage` and `sites.create`; the ownership attestation
    is required once for the whole account. Name the organisation with `X-Zinn-Org` when you belong to
    more than one.

    Args:
        body (AccountImportRequest): The account's sign-in (the `MigrationCredentials` fields;
            every secret is write-only), the sites picked from it, and the attestation.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AccountImportCheck | AccountImportStarted | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: AccountImportRequest,
) -> AccountImportCheck | AccountImportStarted | Error | None:
    """Import a whole hosting account - every picked site, from one sign-in.

     P4-050. A customer leaving a cPanel host with many sites signs in once (`POST /v1/migrations/probe`
    lists the account's `sites`) and picks the sites to bring. Each pick is checked exactly as a new
    site is (the domain rules, duplicates, the organisation's own sites and the plan's remaining room,
    flagged `over_plan_limit` so the screen can offer the plan that fits). With `dry_run` nothing is
    created and the check is answered (200). Otherwise one import job is started (202) with one item per
    valid pick: each item creates its site and starts that site's own migration through the same path as
    `POST /v1/migrations`, ten at a time with no cap on how many, and one site failing never stops the
    others. The sign-in is held in the secret store, never on a row or in a response, and is destroyed
    when the job settles. Requires `hosting.import.manage` and `sites.create`; the ownership attestation
    is required once for the whole account. Name the organisation with `X-Zinn-Org` when you belong to
    more than one.

    Args:
        body (AccountImportRequest): The account's sign-in (the `MigrationCredentials` fields;
            every secret is write-only), the sites picked from it, and the attestation.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AccountImportCheck | AccountImportStarted | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
