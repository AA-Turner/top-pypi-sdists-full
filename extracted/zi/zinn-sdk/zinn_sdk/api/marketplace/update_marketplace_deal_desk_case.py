from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.update_marketplace_deal_desk_case_body import UpdateMarketplaceDealDeskCaseBody
from ...models.update_marketplace_deal_desk_case_response_200 import UpdateMarketplaceDealDeskCaseResponse200
from ...types import Response


def _get_kwargs(
    case_id: UUID,
    *,
    body: UpdateMarketplaceDealDeskCaseBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/admin/marketplace/deal-desk/cases/{case_id}".format(
            case_id=quote(str(case_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | UpdateMarketplaceDealDeskCaseResponse200 | None:
    if response.status_code == 200:
        response_200 = UpdateMarketplaceDealDeskCaseResponse200.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | UpdateMarketplaceDealDeskCaseResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    case_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UpdateMarketplaceDealDeskCaseBody,
) -> Response[Error | UpdateMarketplaceDealDeskCaseResponse200]:
    """Move a deal-desk case's stage and/or assign it (staff, audited).

     marketplace.manage. `stage` (won and lost close the case; any stage reopens it); `assigned_user_id`:
    a staff user from `GET /v1/admin/marketplace/deal-desk/staff`, `me`, or null to unassign. Audited as
    `marketplace.deal_desk.case_updated` with what changed. A request that changes nothing is refused
    (`nothingChanged`).

    Args:
        case_id (UUID):
        body (UpdateMarketplaceDealDeskCaseBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | UpdateMarketplaceDealDeskCaseResponse200]
    """

    kwargs = _get_kwargs(
        case_id=case_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    case_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UpdateMarketplaceDealDeskCaseBody,
) -> Error | UpdateMarketplaceDealDeskCaseResponse200 | None:
    """Move a deal-desk case's stage and/or assign it (staff, audited).

     marketplace.manage. `stage` (won and lost close the case; any stage reopens it); `assigned_user_id`:
    a staff user from `GET /v1/admin/marketplace/deal-desk/staff`, `me`, or null to unassign. Audited as
    `marketplace.deal_desk.case_updated` with what changed. A request that changes nothing is refused
    (`nothingChanged`).

    Args:
        case_id (UUID):
        body (UpdateMarketplaceDealDeskCaseBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | UpdateMarketplaceDealDeskCaseResponse200
    """

    return sync_detailed(
        case_id=case_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    case_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UpdateMarketplaceDealDeskCaseBody,
) -> Response[Error | UpdateMarketplaceDealDeskCaseResponse200]:
    """Move a deal-desk case's stage and/or assign it (staff, audited).

     marketplace.manage. `stage` (won and lost close the case; any stage reopens it); `assigned_user_id`:
    a staff user from `GET /v1/admin/marketplace/deal-desk/staff`, `me`, or null to unassign. Audited as
    `marketplace.deal_desk.case_updated` with what changed. A request that changes nothing is refused
    (`nothingChanged`).

    Args:
        case_id (UUID):
        body (UpdateMarketplaceDealDeskCaseBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | UpdateMarketplaceDealDeskCaseResponse200]
    """

    kwargs = _get_kwargs(
        case_id=case_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    case_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UpdateMarketplaceDealDeskCaseBody,
) -> Error | UpdateMarketplaceDealDeskCaseResponse200 | None:
    """Move a deal-desk case's stage and/or assign it (staff, audited).

     marketplace.manage. `stage` (won and lost close the case; any stage reopens it); `assigned_user_id`:
    a staff user from `GET /v1/admin/marketplace/deal-desk/staff`, `me`, or null to unassign. Audited as
    `marketplace.deal_desk.case_updated` with what changed. A request that changes nothing is refused
    (`nothingChanged`).

    Args:
        case_id (UUID):
        body (UpdateMarketplaceDealDeskCaseBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | UpdateMarketplaceDealDeskCaseResponse200
    """

    return (
        await asyncio_detailed(
            case_id=case_id,
            client=client,
            body=body,
        )
    ).parsed
