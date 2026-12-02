from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.delegated_access_revoke import DelegatedAccessRevoke
from ...models.delegated_access_revoke_result import DelegatedAccessRevokeResult
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    org_id: UUID,
    *,
    body: DelegatedAccessRevoke,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/orgs/{org_id}/delegated-access/revoke".format(
            org_id=quote(str(org_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> DelegatedAccessRevokeResult | Error | None:
    if response.status_code == 200:
        response_200 = DelegatedAccessRevokeResult.from_dict(response.json())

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
) -> Response[DelegatedAccessRevokeResult | Error]:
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
    body: DelegatedAccessRevoke,
) -> Response[DelegatedAccessRevokeResult | Error]:
    """Revoke one person from every site, or from chosen sites.

     Revokes the person's grants in this organisation — all of them when `site_ids` is omitted, or only
    those sites. Rows are kept and marked revoked. A pending person's invitation is withdrawn with their
    last pending grant. When nothing is left their `site_collaborator` membership is removed
    (`membership_removed`). Takes effect on the person's next request, in the app, the API and the CLI
    alike, whatever token they hold: a collaborator's reach is resolved from their live grants on every
    request.

    Idempotent — revoking somebody who holds nothing answers `200` with `revoked: 0`.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (DelegatedAccessRevoke):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DelegatedAccessRevokeResult | Error]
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
    body: DelegatedAccessRevoke,
) -> DelegatedAccessRevokeResult | Error | None:
    """Revoke one person from every site, or from chosen sites.

     Revokes the person's grants in this organisation — all of them when `site_ids` is omitted, or only
    those sites. Rows are kept and marked revoked. A pending person's invitation is withdrawn with their
    last pending grant. When nothing is left their `site_collaborator` membership is removed
    (`membership_removed`). Takes effect on the person's next request, in the app, the API and the CLI
    alike, whatever token they hold: a collaborator's reach is resolved from their live grants on every
    request.

    Idempotent — revoking somebody who holds nothing answers `200` with `revoked: 0`.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (DelegatedAccessRevoke):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DelegatedAccessRevokeResult | Error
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
    body: DelegatedAccessRevoke,
) -> Response[DelegatedAccessRevokeResult | Error]:
    """Revoke one person from every site, or from chosen sites.

     Revokes the person's grants in this organisation — all of them when `site_ids` is omitted, or only
    those sites. Rows are kept and marked revoked. A pending person's invitation is withdrawn with their
    last pending grant. When nothing is left their `site_collaborator` membership is removed
    (`membership_removed`). Takes effect on the person's next request, in the app, the API and the CLI
    alike, whatever token they hold: a collaborator's reach is resolved from their live grants on every
    request.

    Idempotent — revoking somebody who holds nothing answers `200` with `revoked: 0`.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (DelegatedAccessRevoke):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DelegatedAccessRevokeResult | Error]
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
    body: DelegatedAccessRevoke,
) -> DelegatedAccessRevokeResult | Error | None:
    """Revoke one person from every site, or from chosen sites.

     Revokes the person's grants in this organisation — all of them when `site_ids` is omitted, or only
    those sites. Rows are kept and marked revoked. A pending person's invitation is withdrawn with their
    last pending grant. When nothing is left their `site_collaborator` membership is removed
    (`membership_removed`). Takes effect on the person's next request, in the app, the API and the CLI
    alike, whatever token they hold: a collaborator's reach is resolved from their live grants on every
    request.

    Idempotent — revoking somebody who holds nothing answers `200` with `revoked: 0`.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (DelegatedAccessRevoke):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DelegatedAccessRevokeResult | Error
    """

    return (
        await asyncio_detailed(
            org_id=org_id,
            client=client,
            body=body,
        )
    ).parsed
