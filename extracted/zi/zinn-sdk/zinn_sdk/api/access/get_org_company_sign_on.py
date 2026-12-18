from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.org_company_sign_on import OrgCompanySignOn
from ...types import Response


def _get_kwargs(
    org_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/orgs/{org_id}/company-sign-on".format(
            org_id=quote(str(org_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | OrgCompanySignOn | None:
    if response.status_code == 200:
        response_200 = OrgCompanySignOn.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | OrgCompanySignOn]:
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
) -> Response[Error | OrgCompanySignOn]:
    """Whether an org has company sign-on (SSO, SCIM, log forwarding) and why.

     Company sign-on is a paid add-on, USD 9.99 a month per organisation, included in Agency and reseller
    plans and in Zinn® Social Enterprise. `source` says why the org has it (`staff`, `reseller`, `plan`,
    `addon`, `grandfathered`) or `none`; `ends_at` is when a grandfathered grant stops; `offer` is the
    catalogue add-on to buy through `POST /v1/extras/{code}/purchase` (null when entitled). Requires
    `org.read`.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | OrgCompanySignOn]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | OrgCompanySignOn | None:
    """Whether an org has company sign-on (SSO, SCIM, log forwarding) and why.

     Company sign-on is a paid add-on, USD 9.99 a month per organisation, included in Agency and reseller
    plans and in Zinn® Social Enterprise. `source` says why the org has it (`staff`, `reseller`, `plan`,
    `addon`, `grandfathered`) or `none`; `ends_at` is when a grandfathered grant stops; `offer` is the
    catalogue add-on to buy through `POST /v1/extras/{code}/purchase` (null when entitled). Requires
    `org.read`.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | OrgCompanySignOn
    """

    return sync_detailed(
        org_id=org_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | OrgCompanySignOn]:
    """Whether an org has company sign-on (SSO, SCIM, log forwarding) and why.

     Company sign-on is a paid add-on, USD 9.99 a month per organisation, included in Agency and reseller
    plans and in Zinn® Social Enterprise. `source` says why the org has it (`staff`, `reseller`, `plan`,
    `addon`, `grandfathered`) or `none`; `ends_at` is when a grandfathered grant stops; `offer` is the
    catalogue add-on to buy through `POST /v1/extras/{code}/purchase` (null when entitled). Requires
    `org.read`.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | OrgCompanySignOn]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | OrgCompanySignOn | None:
    """Whether an org has company sign-on (SSO, SCIM, log forwarding) and why.

     Company sign-on is a paid add-on, USD 9.99 a month per organisation, included in Agency and reseller
    plans and in Zinn® Social Enterprise. `source` says why the org has it (`staff`, `reseller`, `plan`,
    `addon`, `grandfathered`) or `none`; `ends_at` is when a grandfathered grant stops; `offer` is the
    catalogue add-on to buy through `POST /v1/extras/{code}/purchase` (null when entitled). Requires
    `org.read`.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | OrgCompanySignOn
    """

    return (
        await asyncio_detailed(
            org_id=org_id,
            client=client,
        )
    ).parsed
