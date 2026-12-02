from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.org_merge_report import OrgMergeReport
from ...models.org_merge_request import OrgMergeRequest
from ...types import Response


def _get_kwargs(
    org_id: UUID,
    *,
    body: OrgMergeRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/orgs/{org_id}/merge".format(
            org_id=quote(str(org_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | OrgMergeReport | None:
    if response.status_code == 200:
        response_200 = OrgMergeReport.from_dict(response.json())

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

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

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
) -> Response[Error | OrgMergeReport]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: OrgMergeRequest,
) -> Response[Error | OrgMergeReport]:
    """Merge this organization into another one (staff, audit-logged).

     Moves **every row** the organization owns into `targetOrgId`, re-parents its client organizations,
    folds its memberships in, and closes it so it leaves every org switcher. Requires staff +
    `org.merge` (super-admin only).

    `dryRun` defaults to **true**: the operation runs in full inside a transaction that is then rolled
    back, so the report is the real one — including any unique-constraint collision — without anything
    being committed. Pass `dryRun: false` to commit.

    The report accounts for every row in three separate counts, because they mean different things and
    have different remedies. **`rowsMoved`** arrived at the destination. **`rowsRetained`** stayed
    behind *by design*: invoices, credit notes, the revenue schedule, marketplace sales and site-
    transfer offers name the organization they were recorded against, and an issued invoice may not be
    re-addressed. **`rowsConflicted`** could not move because the destination already holds a row with
    the same natural key; those are left exactly where they were and listed per table so a human can
    settle them. `rowsDiscarded` counts duplicate singleton rows that were removed — each one captured
    in full under `tables[].discarded` first, so nothing leaves without a record.

    **Refused (422)** when the source organization, anything beneath it, or the destination has ever
    taken a payment captured on a **live** gateway; when the destination sits beneath the source; when
    source and destination are the same; or when a table has grown a database update trigger that has
    not been classified as movable or retained.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (OrgMergeRequest): Where this organization's rows are going, and whether to commit.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | OrgMergeReport]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: OrgMergeRequest,
) -> Error | OrgMergeReport | None:
    """Merge this organization into another one (staff, audit-logged).

     Moves **every row** the organization owns into `targetOrgId`, re-parents its client organizations,
    folds its memberships in, and closes it so it leaves every org switcher. Requires staff +
    `org.merge` (super-admin only).

    `dryRun` defaults to **true**: the operation runs in full inside a transaction that is then rolled
    back, so the report is the real one — including any unique-constraint collision — without anything
    being committed. Pass `dryRun: false` to commit.

    The report accounts for every row in three separate counts, because they mean different things and
    have different remedies. **`rowsMoved`** arrived at the destination. **`rowsRetained`** stayed
    behind *by design*: invoices, credit notes, the revenue schedule, marketplace sales and site-
    transfer offers name the organization they were recorded against, and an issued invoice may not be
    re-addressed. **`rowsConflicted`** could not move because the destination already holds a row with
    the same natural key; those are left exactly where they were and listed per table so a human can
    settle them. `rowsDiscarded` counts duplicate singleton rows that were removed — each one captured
    in full under `tables[].discarded` first, so nothing leaves without a record.

    **Refused (422)** when the source organization, anything beneath it, or the destination has ever
    taken a payment captured on a **live** gateway; when the destination sits beneath the source; when
    source and destination are the same; or when a table has grown a database update trigger that has
    not been classified as movable or retained.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (OrgMergeRequest): Where this organization's rows are going, and whether to commit.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | OrgMergeReport
    """

    return sync_detailed(
        org_id=org_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: OrgMergeRequest,
) -> Response[Error | OrgMergeReport]:
    """Merge this organization into another one (staff, audit-logged).

     Moves **every row** the organization owns into `targetOrgId`, re-parents its client organizations,
    folds its memberships in, and closes it so it leaves every org switcher. Requires staff +
    `org.merge` (super-admin only).

    `dryRun` defaults to **true**: the operation runs in full inside a transaction that is then rolled
    back, so the report is the real one — including any unique-constraint collision — without anything
    being committed. Pass `dryRun: false` to commit.

    The report accounts for every row in three separate counts, because they mean different things and
    have different remedies. **`rowsMoved`** arrived at the destination. **`rowsRetained`** stayed
    behind *by design*: invoices, credit notes, the revenue schedule, marketplace sales and site-
    transfer offers name the organization they were recorded against, and an issued invoice may not be
    re-addressed. **`rowsConflicted`** could not move because the destination already holds a row with
    the same natural key; those are left exactly where they were and listed per table so a human can
    settle them. `rowsDiscarded` counts duplicate singleton rows that were removed — each one captured
    in full under `tables[].discarded` first, so nothing leaves without a record.

    **Refused (422)** when the source organization, anything beneath it, or the destination has ever
    taken a payment captured on a **live** gateway; when the destination sits beneath the source; when
    source and destination are the same; or when a table has grown a database update trigger that has
    not been classified as movable or retained.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (OrgMergeRequest): Where this organization's rows are going, and whether to commit.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | OrgMergeReport]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: OrgMergeRequest,
) -> Error | OrgMergeReport | None:
    """Merge this organization into another one (staff, audit-logged).

     Moves **every row** the organization owns into `targetOrgId`, re-parents its client organizations,
    folds its memberships in, and closes it so it leaves every org switcher. Requires staff +
    `org.merge` (super-admin only).

    `dryRun` defaults to **true**: the operation runs in full inside a transaction that is then rolled
    back, so the report is the real one — including any unique-constraint collision — without anything
    being committed. Pass `dryRun: false` to commit.

    The report accounts for every row in three separate counts, because they mean different things and
    have different remedies. **`rowsMoved`** arrived at the destination. **`rowsRetained`** stayed
    behind *by design*: invoices, credit notes, the revenue schedule, marketplace sales and site-
    transfer offers name the organization they were recorded against, and an issued invoice may not be
    re-addressed. **`rowsConflicted`** could not move because the destination already holds a row with
    the same natural key; those are left exactly where they were and listed per table so a human can
    settle them. `rowsDiscarded` counts duplicate singleton rows that were removed — each one captured
    in full under `tables[].discarded` first, so nothing leaves without a record.

    **Refused (422)** when the source organization, anything beneath it, or the destination has ever
    taken a payment captured on a **live** gateway; when the destination sits beneath the source; when
    source and destination are the same; or when a table has grown a database update trigger that has
    not been classified as movable or retained.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (OrgMergeRequest): Where this organization's rows are going, and whether to commit.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | OrgMergeReport
    """

    return (
        await asyncio_detailed(
            org_id=org_id,
            client=client,
            body=body,
        )
    ).parsed
