from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_ai_move_intake import AdminAiMoveIntake
from ...models.ai_move_staff import AiMoveStaff
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: AdminAiMoveIntake,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/ai-moves",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AiMoveStaff | Error | None:
    if response.status_code == 201:
        response_201 = AiMoveStaff.from_dict(response.json())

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[AiMoveStaff | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AdminAiMoveIntake,
) -> Response[AiMoveStaff | Error]:
    """Paste a customer's details and start an AI Move into their account (staff).

     Owner, 2026-10-21: staff "paste the details in there and get one moved and select whose account it
    goes into". The same intake as `requestAiMove` plus `org_id`; the access goes to Vault, the customer
    is told on a ticket opened for them, and the action is audit-logged. No eligibility gate (this is
    our team acting); the workflow still checks good standing before any spend. Requires staff
    `extras.fulfil`.

    Args:
        body (AdminAiMoveIntake):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AiMoveStaff | Error]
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
    body: AdminAiMoveIntake,
) -> AiMoveStaff | Error | None:
    """Paste a customer's details and start an AI Move into their account (staff).

     Owner, 2026-10-21: staff "paste the details in there and get one moved and select whose account it
    goes into". The same intake as `requestAiMove` plus `org_id`; the access goes to Vault, the customer
    is told on a ticket opened for them, and the action is audit-logged. No eligibility gate (this is
    our team acting); the workflow still checks good standing before any spend. Requires staff
    `extras.fulfil`.

    Args:
        body (AdminAiMoveIntake):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AiMoveStaff | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AdminAiMoveIntake,
) -> Response[AiMoveStaff | Error]:
    """Paste a customer's details and start an AI Move into their account (staff).

     Owner, 2026-10-21: staff "paste the details in there and get one moved and select whose account it
    goes into". The same intake as `requestAiMove` plus `org_id`; the access goes to Vault, the customer
    is told on a ticket opened for them, and the action is audit-logged. No eligibility gate (this is
    our team acting); the workflow still checks good standing before any spend. Requires staff
    `extras.fulfil`.

    Args:
        body (AdminAiMoveIntake):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AiMoveStaff | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: AdminAiMoveIntake,
) -> AiMoveStaff | Error | None:
    """Paste a customer's details and start an AI Move into their account (staff).

     Owner, 2026-10-21: staff "paste the details in there and get one moved and select whose account it
    goes into". The same intake as `requestAiMove` plus `org_id`; the access goes to Vault, the customer
    is told on a ticket opened for them, and the action is audit-logged. No eligibility gate (this is
    our team acting); the workflow still checks good standing before any spend. Requires staff
    `extras.fulfil`.

    Args:
        body (AdminAiMoveIntake):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AiMoveStaff | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
