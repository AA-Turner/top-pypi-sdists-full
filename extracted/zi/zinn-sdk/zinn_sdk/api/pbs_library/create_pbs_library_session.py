from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.pbs_library_session import PbsLibrarySession
from ...models.pbs_library_session_input import PbsLibrarySessionInput
from ...types import Response


def _get_kwargs(
    *,
    body: PbsLibrarySessionInput,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/pbs-library/sessions",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PbsLibrarySession | None:
    if response.status_code == 201:
        response_201 = PbsLibrarySession.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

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
) -> Response[Error | PbsLibrarySession]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PbsLibrarySessionInput,
) -> Response[Error | PbsLibrarySession]:
    """Start a cloud-library session for a licensed site.

     Called server-side by Page Builder Sandwich. The request is signed with the site's licensing install
    secret key: `signature = hex(HMAC-SHA256(install_secret_key, "zinn-pbs-
    library/v1\\n{product}\\n{install_id}\\n{license_id}\\n{site_url}
    \\n{timestamp}\\n{nonce}"))`. The engine reads the install from the licensing vendor with the
    product's keys, recomputes the signature, and checks the licence (active, this product, a paid
    plan). A proof older than 5 minutes (`proof_expired`) or seen before (`proof_replayed`) is `401`; a
    wrong signature or a lapsed licence `403` `licence_refused`; a free plan `403` `pro_required`; a
    vendor that cannot be reached `503` `licence_unverifiable`. The token is returned once and lives 30
    days. Budget 30/hour per IP.

    Args:
        body (PbsLibrarySessionInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PbsLibrarySession]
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
    body: PbsLibrarySessionInput,
) -> Error | PbsLibrarySession | None:
    """Start a cloud-library session for a licensed site.

     Called server-side by Page Builder Sandwich. The request is signed with the site's licensing install
    secret key: `signature = hex(HMAC-SHA256(install_secret_key, "zinn-pbs-
    library/v1\\n{product}\\n{install_id}\\n{license_id}\\n{site_url}
    \\n{timestamp}\\n{nonce}"))`. The engine reads the install from the licensing vendor with the
    product's keys, recomputes the signature, and checks the licence (active, this product, a paid
    plan). A proof older than 5 minutes (`proof_expired`) or seen before (`proof_replayed`) is `401`; a
    wrong signature or a lapsed licence `403` `licence_refused`; a free plan `403` `pro_required`; a
    vendor that cannot be reached `503` `licence_unverifiable`. The token is returned once and lives 30
    days. Budget 30/hour per IP.

    Args:
        body (PbsLibrarySessionInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PbsLibrarySession
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PbsLibrarySessionInput,
) -> Response[Error | PbsLibrarySession]:
    """Start a cloud-library session for a licensed site.

     Called server-side by Page Builder Sandwich. The request is signed with the site's licensing install
    secret key: `signature = hex(HMAC-SHA256(install_secret_key, "zinn-pbs-
    library/v1\\n{product}\\n{install_id}\\n{license_id}\\n{site_url}
    \\n{timestamp}\\n{nonce}"))`. The engine reads the install from the licensing vendor with the
    product's keys, recomputes the signature, and checks the licence (active, this product, a paid
    plan). A proof older than 5 minutes (`proof_expired`) or seen before (`proof_replayed`) is `401`; a
    wrong signature or a lapsed licence `403` `licence_refused`; a free plan `403` `pro_required`; a
    vendor that cannot be reached `503` `licence_unverifiable`. The token is returned once and lives 30
    days. Budget 30/hour per IP.

    Args:
        body (PbsLibrarySessionInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PbsLibrarySession]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: PbsLibrarySessionInput,
) -> Error | PbsLibrarySession | None:
    """Start a cloud-library session for a licensed site.

     Called server-side by Page Builder Sandwich. The request is signed with the site's licensing install
    secret key: `signature = hex(HMAC-SHA256(install_secret_key, "zinn-pbs-
    library/v1\\n{product}\\n{install_id}\\n{license_id}\\n{site_url}
    \\n{timestamp}\\n{nonce}"))`. The engine reads the install from the licensing vendor with the
    product's keys, recomputes the signature, and checks the licence (active, this product, a paid
    plan). A proof older than 5 minutes (`proof_expired`) or seen before (`proof_replayed`) is `401`; a
    wrong signature or a lapsed licence `403` `licence_refused`; a free plan `403` `pro_required`; a
    vendor that cannot be reached `503` `licence_unverifiable`. The token is returned once and lives 30
    days. Budget 30/hour per IP.

    Args:
        body (PbsLibrarySessionInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PbsLibrarySession
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
