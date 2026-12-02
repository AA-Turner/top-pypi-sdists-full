from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_capacity import SiteCapacity
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/capacity",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SiteCapacity | None:
    if response.status_code == 200:
        response_200 = SiteCapacity.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteCapacity]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | SiteCapacity]:
    """Whether this organization may create another site, and how much room is left.

     The site cap **as `POST /v1/sites` would apply it**, answered before the customer fills the form in
    rather than after. Until this existed the cap was reachable only by failing: the create refused with
    `SITE_QUOTA_EXCEEDED` or `PLAN_REQUIRED` at the end of a three-step wizard, which is the worst
    moment to learn a plan is full.

    It resolves through the same function the refusal does, so the screen and the refusal cannot
    disagree. It is **advisory and takes no lock**: another member of the organization may take the last
    slot between this answer and the create, in which case the create still refuses. The engine is the
    control; this endpoint is what lets a client disable a button *with a reason* instead of letting it
    fail.

    `has_room` is always answered — it discloses nothing a caller cannot obtain by POSTing — but every
    **figure** is gated twice: on the `billing.view` permission (plan size is what that permission
    means) and on whether the governing plan belongs to an organization already inside the caller's
    scope. Under hierarchical tenancy the plan may be an ancestor's and `used` is counted across that
    ancestor's whole subtree, so a client-org member is told their plan is managed elsewhere rather than
    handed an aggregate over sibling tenants.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteCapacity]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Error | SiteCapacity | None:
    """Whether this organization may create another site, and how much room is left.

     The site cap **as `POST /v1/sites` would apply it**, answered before the customer fills the form in
    rather than after. Until this existed the cap was reachable only by failing: the create refused with
    `SITE_QUOTA_EXCEEDED` or `PLAN_REQUIRED` at the end of a three-step wizard, which is the worst
    moment to learn a plan is full.

    It resolves through the same function the refusal does, so the screen and the refusal cannot
    disagree. It is **advisory and takes no lock**: another member of the organization may take the last
    slot between this answer and the create, in which case the create still refuses. The engine is the
    control; this endpoint is what lets a client disable a button *with a reason* instead of letting it
    fail.

    `has_room` is always answered — it discloses nothing a caller cannot obtain by POSTing — but every
    **figure** is gated twice: on the `billing.view` permission (plan size is what that permission
    means) and on whether the governing plan belongs to an organization already inside the caller's
    scope. Under hierarchical tenancy the plan may be an ancestor's and `used` is counted across that
    ancestor's whole subtree, so a client-org member is told their plan is managed elsewhere rather than
    handed an aggregate over sibling tenants.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteCapacity
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | SiteCapacity]:
    """Whether this organization may create another site, and how much room is left.

     The site cap **as `POST /v1/sites` would apply it**, answered before the customer fills the form in
    rather than after. Until this existed the cap was reachable only by failing: the create refused with
    `SITE_QUOTA_EXCEEDED` or `PLAN_REQUIRED` at the end of a three-step wizard, which is the worst
    moment to learn a plan is full.

    It resolves through the same function the refusal does, so the screen and the refusal cannot
    disagree. It is **advisory and takes no lock**: another member of the organization may take the last
    slot between this answer and the create, in which case the create still refuses. The engine is the
    control; this endpoint is what lets a client disable a button *with a reason* instead of letting it
    fail.

    `has_room` is always answered — it discloses nothing a caller cannot obtain by POSTing — but every
    **figure** is gated twice: on the `billing.view` permission (plan size is what that permission
    means) and on whether the governing plan belongs to an organization already inside the caller's
    scope. Under hierarchical tenancy the plan may be an ancestor's and `used` is counted across that
    ancestor's whole subtree, so a client-org member is told their plan is managed elsewhere rather than
    handed an aggregate over sibling tenants.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteCapacity]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Error | SiteCapacity | None:
    """Whether this organization may create another site, and how much room is left.

     The site cap **as `POST /v1/sites` would apply it**, answered before the customer fills the form in
    rather than after. Until this existed the cap was reachable only by failing: the create refused with
    `SITE_QUOTA_EXCEEDED` or `PLAN_REQUIRED` at the end of a three-step wizard, which is the worst
    moment to learn a plan is full.

    It resolves through the same function the refusal does, so the screen and the refusal cannot
    disagree. It is **advisory and takes no lock**: another member of the organization may take the last
    slot between this answer and the create, in which case the create still refuses. The engine is the
    control; this endpoint is what lets a client disable a button *with a reason* instead of letting it
    fail.

    `has_room` is always answered — it discloses nothing a caller cannot obtain by POSTing — but every
    **figure** is gated twice: on the `billing.view` permission (plan size is what that permission
    means) and on whether the governing plan belongs to an organization already inside the caller's
    scope. Under hierarchical tenancy the plan may be an ancestor's and `used` is counted across that
    ancestor's whole subtree, so a client-org member is told their plan is managed elsewhere rather than
    handed an aggregate over sibling tenants.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteCapacity
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
        )
    ).parsed
