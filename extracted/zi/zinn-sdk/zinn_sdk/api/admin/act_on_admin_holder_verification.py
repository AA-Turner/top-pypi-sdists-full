from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.act_on_admin_holder_verification_action import ActOnAdminHolderVerificationAction
from ...models.error import Error
from ...models.holder_verification_action import HolderVerificationAction
from ...models.holder_verification_staff import HolderVerificationStaff
from ...types import UNSET, Response, Unset


def _get_kwargs(
    case_id: UUID,
    action: ActOnAdminHolderVerificationAction,
    *,
    body: HolderVerificationAction | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/holder-verifications/{case_id}/{action}".format(
            case_id=quote(str(case_id), safe=""),
            action=quote(str(action), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | HolderVerificationStaff | None:
    if response.status_code == 200:
        response_200 = HolderVerificationStaff.from_dict(response.json())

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | HolderVerificationStaff]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    case_id: UUID,
    action: ActOnAdminHolderVerificationAction,
    *,
    client: AuthenticatedClient | Client,
    body: HolderVerificationAction | Unset = UNSET,
) -> Response[Error | HolderVerificationStaff]:
    """A staff decision on a holder-verification case.

     `confirm` — a detected case is real: tell the customer (optionally fixing `deadline_at` /
    `holder_kind`). `request-changes` — send it back with a `message` shown on the customer's domain
    page. `approve` — accept the documents and hand them to the registrar through the registrar adapter
    as signed 7-day links (Openprovider: the domain owner handle's `attached_files`, read back before
    success); a registrar refusal revokes the links and answers `503` with nothing submitted. `close` —
    `outcome` `verified`, `cancelled` or `expired`; every link dies. `links` — revoke and re-issue 7-day
    links for a submitted case. Every decision is audit-logged. Requires
    `platform.holder_verification.review`.

    Args:
        case_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        action (ActOnAdminHolderVerificationAction):
        body (HolderVerificationAction | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | HolderVerificationStaff]
    """

    kwargs = _get_kwargs(
        case_id=case_id,
        action=action,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    case_id: UUID,
    action: ActOnAdminHolderVerificationAction,
    *,
    client: AuthenticatedClient | Client,
    body: HolderVerificationAction | Unset = UNSET,
) -> Error | HolderVerificationStaff | None:
    """A staff decision on a holder-verification case.

     `confirm` — a detected case is real: tell the customer (optionally fixing `deadline_at` /
    `holder_kind`). `request-changes` — send it back with a `message` shown on the customer's domain
    page. `approve` — accept the documents and hand them to the registrar through the registrar adapter
    as signed 7-day links (Openprovider: the domain owner handle's `attached_files`, read back before
    success); a registrar refusal revokes the links and answers `503` with nothing submitted. `close` —
    `outcome` `verified`, `cancelled` or `expired`; every link dies. `links` — revoke and re-issue 7-day
    links for a submitted case. Every decision is audit-logged. Requires
    `platform.holder_verification.review`.

    Args:
        case_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        action (ActOnAdminHolderVerificationAction):
        body (HolderVerificationAction | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | HolderVerificationStaff
    """

    return sync_detailed(
        case_id=case_id,
        action=action,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    case_id: UUID,
    action: ActOnAdminHolderVerificationAction,
    *,
    client: AuthenticatedClient | Client,
    body: HolderVerificationAction | Unset = UNSET,
) -> Response[Error | HolderVerificationStaff]:
    """A staff decision on a holder-verification case.

     `confirm` — a detected case is real: tell the customer (optionally fixing `deadline_at` /
    `holder_kind`). `request-changes` — send it back with a `message` shown on the customer's domain
    page. `approve` — accept the documents and hand them to the registrar through the registrar adapter
    as signed 7-day links (Openprovider: the domain owner handle's `attached_files`, read back before
    success); a registrar refusal revokes the links and answers `503` with nothing submitted. `close` —
    `outcome` `verified`, `cancelled` or `expired`; every link dies. `links` — revoke and re-issue 7-day
    links for a submitted case. Every decision is audit-logged. Requires
    `platform.holder_verification.review`.

    Args:
        case_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        action (ActOnAdminHolderVerificationAction):
        body (HolderVerificationAction | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | HolderVerificationStaff]
    """

    kwargs = _get_kwargs(
        case_id=case_id,
        action=action,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    case_id: UUID,
    action: ActOnAdminHolderVerificationAction,
    *,
    client: AuthenticatedClient | Client,
    body: HolderVerificationAction | Unset = UNSET,
) -> Error | HolderVerificationStaff | None:
    """A staff decision on a holder-verification case.

     `confirm` — a detected case is real: tell the customer (optionally fixing `deadline_at` /
    `holder_kind`). `request-changes` — send it back with a `message` shown on the customer's domain
    page. `approve` — accept the documents and hand them to the registrar through the registrar adapter
    as signed 7-day links (Openprovider: the domain owner handle's `attached_files`, read back before
    success); a registrar refusal revokes the links and answers `503` with nothing submitted. `close` —
    `outcome` `verified`, `cancelled` or `expired`; every link dies. `links` — revoke and re-issue 7-day
    links for a submitted case. Every decision is audit-logged. Requires
    `platform.holder_verification.review`.

    Args:
        case_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        action (ActOnAdminHolderVerificationAction):
        body (HolderVerificationAction | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | HolderVerificationStaff
    """

    return (
        await asyncio_detailed(
            case_id=case_id,
            action=action,
            client=client,
            body=body,
        )
    ).parsed
