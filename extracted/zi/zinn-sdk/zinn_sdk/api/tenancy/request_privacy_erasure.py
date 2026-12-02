from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.privacy_erasure_create import PrivacyErasureCreate
from ...models.privacy_request import PrivacyRequest
from ...types import Response


def _get_kwargs(
    org_id: UUID,
    *,
    body: PrivacyErasureCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/orgs/{org_id}/privacy/erasure".format(
            org_id=quote(str(org_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | PrivacyRequest | None:
    if response.status_code == 200:
        response_200 = PrivacyRequest.from_dict(response.json())

        return response_200

    if response.status_code == 202:
        response_202 = PrivacyRequest.from_dict(response.json())

        return response_202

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
) -> Response[Error | PrivacyRequest]:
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
    body: PrivacyErasureCreate,
) -> Response[Error | PrivacyRequest]:
    """Ask for this organization's account to be erased (GDPR Art. 17).

     Double confirmation — `confirm_name` must equal the organization's name exactly AND `acknowledge`
    must be `true` (**422** otherwise) — plus a sign-in from the last five minutes (`403
    STEP_UP_REQUIRED`). Every renewal stops **now**, so nothing is billed after the request. The erasure
    runs after the cooling-off period (14 days) unless it is cancelled: the account is closed through
    the ordinary closure (sites torn down, client orgs re-parented), members who belong to no other org
    are pseudonymised and deleted from the identity provider, and contact details and free text in every
    other org-scoped record are overwritten. Invoices, credit notes, payments, orders and subscriptions
    are tax records and are kept unaltered until `retain_until` (10 years after the year of the last
    invoice), as the law requires. An org with an unpaid balance is refused (**409**). A request already
    scheduled is returned with **200**.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (PrivacyErasureCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PrivacyRequest]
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
    body: PrivacyErasureCreate,
) -> Error | PrivacyRequest | None:
    """Ask for this organization's account to be erased (GDPR Art. 17).

     Double confirmation — `confirm_name` must equal the organization's name exactly AND `acknowledge`
    must be `true` (**422** otherwise) — plus a sign-in from the last five minutes (`403
    STEP_UP_REQUIRED`). Every renewal stops **now**, so nothing is billed after the request. The erasure
    runs after the cooling-off period (14 days) unless it is cancelled: the account is closed through
    the ordinary closure (sites torn down, client orgs re-parented), members who belong to no other org
    are pseudonymised and deleted from the identity provider, and contact details and free text in every
    other org-scoped record are overwritten. Invoices, credit notes, payments, orders and subscriptions
    are tax records and are kept unaltered until `retain_until` (10 years after the year of the last
    invoice), as the law requires. An org with an unpaid balance is refused (**409**). A request already
    scheduled is returned with **200**.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (PrivacyErasureCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PrivacyRequest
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
    body: PrivacyErasureCreate,
) -> Response[Error | PrivacyRequest]:
    """Ask for this organization's account to be erased (GDPR Art. 17).

     Double confirmation — `confirm_name` must equal the organization's name exactly AND `acknowledge`
    must be `true` (**422** otherwise) — plus a sign-in from the last five minutes (`403
    STEP_UP_REQUIRED`). Every renewal stops **now**, so nothing is billed after the request. The erasure
    runs after the cooling-off period (14 days) unless it is cancelled: the account is closed through
    the ordinary closure (sites torn down, client orgs re-parented), members who belong to no other org
    are pseudonymised and deleted from the identity provider, and contact details and free text in every
    other org-scoped record are overwritten. Invoices, credit notes, payments, orders and subscriptions
    are tax records and are kept unaltered until `retain_until` (10 years after the year of the last
    invoice), as the law requires. An org with an unpaid balance is refused (**409**). A request already
    scheduled is returned with **200**.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (PrivacyErasureCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PrivacyRequest]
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
    body: PrivacyErasureCreate,
) -> Error | PrivacyRequest | None:
    """Ask for this organization's account to be erased (GDPR Art. 17).

     Double confirmation — `confirm_name` must equal the organization's name exactly AND `acknowledge`
    must be `true` (**422** otherwise) — plus a sign-in from the last five minutes (`403
    STEP_UP_REQUIRED`). Every renewal stops **now**, so nothing is billed after the request. The erasure
    runs after the cooling-off period (14 days) unless it is cancelled: the account is closed through
    the ordinary closure (sites torn down, client orgs re-parented), members who belong to no other org
    are pseudonymised and deleted from the identity provider, and contact details and free text in every
    other org-scoped record are overwritten. Invoices, credit notes, payments, orders and subscriptions
    are tax records and are kept unaltered until `retain_until` (10 years after the year of the last
    invoice), as the law requires. An org with an unpaid balance is refused (**409**). A request already
    scheduled is returned with **200**.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (PrivacyErasureCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PrivacyRequest
    """

    return (
        await asyncio_detailed(
            org_id=org_id,
            client=client,
            body=body,
        )
    ).parsed
