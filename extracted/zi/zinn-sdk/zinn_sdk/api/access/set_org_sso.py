from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.org_sso import OrgSso
from ...models.org_sso_input import OrgSsoInput
from ...types import Response


def _get_kwargs(
    org_id: UUID,
    *,
    body: OrgSsoInput,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/orgs/{org_id}/sso".format(
            org_id=quote(str(org_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | OrgSso | None:
    if response.status_code == 200:
        response_200 = OrgSso.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 402:
        response_402 = Error.from_dict(response.json())

        return response_402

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | OrgSso]:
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
    body: OrgSsoInput,
) -> Response[Error | OrgSso]:
    """Connect or update an org's SAML identity provider.

     Creates or replaces the org's SAML identity provider in Keycloak and records it. Assertions must be
    signed by the given certificate and the identity provider's e-mail claim is never trusted to take
    over an existing account. Requires `org.update`; audit-logged (`org.sso.created` /
    `org.sso.updated`). 503 when the identity broker cannot be reached (nothing is saved).

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (OrgSsoInput): An org's SAML identity provider - public metadata only.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | OrgSso]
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
    body: OrgSsoInput,
) -> Error | OrgSso | None:
    """Connect or update an org's SAML identity provider.

     Creates or replaces the org's SAML identity provider in Keycloak and records it. Assertions must be
    signed by the given certificate and the identity provider's e-mail claim is never trusted to take
    over an existing account. Requires `org.update`; audit-logged (`org.sso.created` /
    `org.sso.updated`). 503 when the identity broker cannot be reached (nothing is saved).

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (OrgSsoInput): An org's SAML identity provider - public metadata only.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | OrgSso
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
    body: OrgSsoInput,
) -> Response[Error | OrgSso]:
    """Connect or update an org's SAML identity provider.

     Creates or replaces the org's SAML identity provider in Keycloak and records it. Assertions must be
    signed by the given certificate and the identity provider's e-mail claim is never trusted to take
    over an existing account. Requires `org.update`; audit-logged (`org.sso.created` /
    `org.sso.updated`). 503 when the identity broker cannot be reached (nothing is saved).

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (OrgSsoInput): An org's SAML identity provider - public metadata only.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | OrgSso]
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
    body: OrgSsoInput,
) -> Error | OrgSso | None:
    """Connect or update an org's SAML identity provider.

     Creates or replaces the org's SAML identity provider in Keycloak and records it. Assertions must be
    signed by the given certificate and the identity provider's e-mail claim is never trusted to take
    over an existing account. Requires `org.update`; audit-logged (`org.sso.created` /
    `org.sso.updated`). 503 when the identity broker cannot be reached (nothing is saved).

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (OrgSsoInput): An org's SAML identity provider - public metadata only.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | OrgSso
    """

    return (
        await asyncio_detailed(
            org_id=org_id,
            client=client,
            body=body,
        )
    ).parsed
