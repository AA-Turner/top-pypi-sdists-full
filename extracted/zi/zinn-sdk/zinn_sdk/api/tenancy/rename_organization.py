from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.organization import Organization
from ...models.organization_rename import OrganizationRename
from ...types import Response


def _get_kwargs(
    org_id: UUID,
    *,
    body: OrganizationRename,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/orgs/{org_id}".format(
            org_id=quote(str(org_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | Organization | None:
    if response.status_code == 200:
        response_200 = Organization.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | Organization]:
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
    body: OrganizationRename,
) -> Response[Error | Organization]:
    """Rename an organization.

     ⛔ Deliberately narrow: only `name`. `type`, `parent_org_id` and `default_currency` are **not**
    editable here — re-parenting moves a whole billing relationship and is `tenancy.offboarding`'s job.
    ⭐ The currency is not un-changeable, it simply is not a patchable field: it has its own route, `POST
    /v1/orgs/{orgId}/billing-currency` (`changeOrganizationBillingCurrency`), because re-denominating
    converts the wallet and re-prices live subscriptions rather than writing one column. This
    description read "a currency change would leave stored prices and issued invoices denominated in
    something the org no longer claims (#501)" until 2026-08-31, which was true of a patch and was read
    as *"it cannot be done"*. Requires `org.update` **on that org**; an org you cannot reach answers 404
    rather than 403, the same as the GET, so this is never an existence oracle.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (OrganizationRename):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | Organization]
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
    body: OrganizationRename,
) -> Error | Organization | None:
    """Rename an organization.

     ⛔ Deliberately narrow: only `name`. `type`, `parent_org_id` and `default_currency` are **not**
    editable here — re-parenting moves a whole billing relationship and is `tenancy.offboarding`'s job.
    ⭐ The currency is not un-changeable, it simply is not a patchable field: it has its own route, `POST
    /v1/orgs/{orgId}/billing-currency` (`changeOrganizationBillingCurrency`), because re-denominating
    converts the wallet and re-prices live subscriptions rather than writing one column. This
    description read "a currency change would leave stored prices and issued invoices denominated in
    something the org no longer claims (#501)" until 2026-08-31, which was true of a patch and was read
    as *"it cannot be done"*. Requires `org.update` **on that org**; an org you cannot reach answers 404
    rather than 403, the same as the GET, so this is never an existence oracle.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (OrganizationRename):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | Organization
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
    body: OrganizationRename,
) -> Response[Error | Organization]:
    """Rename an organization.

     ⛔ Deliberately narrow: only `name`. `type`, `parent_org_id` and `default_currency` are **not**
    editable here — re-parenting moves a whole billing relationship and is `tenancy.offboarding`'s job.
    ⭐ The currency is not un-changeable, it simply is not a patchable field: it has its own route, `POST
    /v1/orgs/{orgId}/billing-currency` (`changeOrganizationBillingCurrency`), because re-denominating
    converts the wallet and re-prices live subscriptions rather than writing one column. This
    description read "a currency change would leave stored prices and issued invoices denominated in
    something the org no longer claims (#501)" until 2026-08-31, which was true of a patch and was read
    as *"it cannot be done"*. Requires `org.update` **on that org**; an org you cannot reach answers 404
    rather than 403, the same as the GET, so this is never an existence oracle.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (OrganizationRename):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | Organization]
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
    body: OrganizationRename,
) -> Error | Organization | None:
    """Rename an organization.

     ⛔ Deliberately narrow: only `name`. `type`, `parent_org_id` and `default_currency` are **not**
    editable here — re-parenting moves a whole billing relationship and is `tenancy.offboarding`'s job.
    ⭐ The currency is not un-changeable, it simply is not a patchable field: it has its own route, `POST
    /v1/orgs/{orgId}/billing-currency` (`changeOrganizationBillingCurrency`), because re-denominating
    converts the wallet and re-prices live subscriptions rather than writing one column. This
    description read "a currency change would leave stored prices and issued invoices denominated in
    something the org no longer claims (#501)" until 2026-08-31, which was true of a patch and was read
    as *"it cannot be done"*. Requires `org.update` **on that org**; an org you cannot reach answers 404
    rather than 403, the same as the GET, so this is never an existence oracle.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (OrganizationRename):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | Organization
    """

    return (
        await asyncio_detailed(
            org_id=org_id,
            client=client,
            body=body,
        )
    ).parsed
