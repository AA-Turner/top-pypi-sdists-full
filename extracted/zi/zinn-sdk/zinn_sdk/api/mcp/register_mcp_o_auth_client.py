from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.o_auth_client_registration_request import OAuthClientRegistrationRequest
from ...models.o_auth_client_registration_response import OAuthClientRegistrationResponse
from ...models.o_auth_error_response import OAuthErrorResponse
from ...types import Response


def _get_kwargs(
    *,
    body: OAuthClientRegistrationRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/oauth/register",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> OAuthClientRegistrationResponse | OAuthErrorResponse | None:
    if response.status_code == 201:
        response_201 = OAuthClientRegistrationResponse.from_dict(response.json())

        return response_201

    if response.status_code == 400:
        response_400 = OAuthErrorResponse.from_dict(response.json())

        return response_400

    if response.status_code == 429:
        response_429 = OAuthErrorResponse.from_dict(response.json())

        return response_429

    if response.status_code == 503:
        response_503 = OAuthErrorResponse.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[OAuthClientRegistrationResponse | OAuthErrorResponse]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: OAuthClientRegistrationRequest,
) -> Response[OAuthClientRegistrationResponse | OAuthErrorResponse]:
    """Register an AI app as an OAuth client (RFC 7591 dynamic client registration).

     Open registration, as both connector directories require. `redirect_uris` must be https, loopback
    http or an app scheme; a public client (`none`) uses PKCE only, a confidential one receives a
    `client_secret` once (stored only as a hash). Bounded per source address per hour. Registering
    grants nothing: a person still has to approve the app on the consent page. Unauthenticated.

    Args:
        body (OAuthClientRegistrationRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[OAuthClientRegistrationResponse | OAuthErrorResponse]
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
    body: OAuthClientRegistrationRequest,
) -> OAuthClientRegistrationResponse | OAuthErrorResponse | None:
    """Register an AI app as an OAuth client (RFC 7591 dynamic client registration).

     Open registration, as both connector directories require. `redirect_uris` must be https, loopback
    http or an app scheme; a public client (`none`) uses PKCE only, a confidential one receives a
    `client_secret` once (stored only as a hash). Bounded per source address per hour. Registering
    grants nothing: a person still has to approve the app on the consent page. Unauthenticated.

    Args:
        body (OAuthClientRegistrationRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        OAuthClientRegistrationResponse | OAuthErrorResponse
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: OAuthClientRegistrationRequest,
) -> Response[OAuthClientRegistrationResponse | OAuthErrorResponse]:
    """Register an AI app as an OAuth client (RFC 7591 dynamic client registration).

     Open registration, as both connector directories require. `redirect_uris` must be https, loopback
    http or an app scheme; a public client (`none`) uses PKCE only, a confidential one receives a
    `client_secret` once (stored only as a hash). Bounded per source address per hour. Registering
    grants nothing: a person still has to approve the app on the consent page. Unauthenticated.

    Args:
        body (OAuthClientRegistrationRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[OAuthClientRegistrationResponse | OAuthErrorResponse]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: OAuthClientRegistrationRequest,
) -> OAuthClientRegistrationResponse | OAuthErrorResponse | None:
    """Register an AI app as an OAuth client (RFC 7591 dynamic client registration).

     Open registration, as both connector directories require. `redirect_uris` must be https, loopback
    http or an app scheme; a public client (`none`) uses PKCE only, a confidential one receives a
    `client_secret` once (stored only as a hash). Bounded per source address per hour. Registering
    grants nothing: a person still has to approve the app on the consent page. Unauthenticated.

    Args:
        body (OAuthClientRegistrationRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        OAuthClientRegistrationResponse | OAuthErrorResponse
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
