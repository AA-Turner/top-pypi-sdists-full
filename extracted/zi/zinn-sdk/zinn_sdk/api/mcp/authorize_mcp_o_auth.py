from http import HTTPStatus
from typing import Any, cast

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.authorize_mcp_o_auth_code_challenge_method import AuthorizeMcpOAuthCodeChallengeMethod
from ...models.authorize_mcp_o_auth_response_type import AuthorizeMcpOAuthResponseType
from ...models.o_auth_error_response import OAuthErrorResponse
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    response_type: AuthorizeMcpOAuthResponseType,
    client_id: str,
    redirect_uri: str,
    code_challenge: str,
    code_challenge_method: AuthorizeMcpOAuthCodeChallengeMethod,
    state: str | Unset = UNSET,
    scope: str | Unset = UNSET,
    resource: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_response_type = response_type.value
    params["response_type"] = json_response_type

    params["client_id"] = client_id

    params["redirect_uri"] = redirect_uri

    params["code_challenge"] = code_challenge

    json_code_challenge_method = code_challenge_method.value
    params["code_challenge_method"] = json_code_challenge_method

    params["state"] = state

    params["scope"] = scope

    params["resource"] = resource

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/oauth/authorize",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | OAuthErrorResponse | None:
    if response.status_code == 302:
        response_302 = cast(Any, None)
        return response_302

    if response.status_code == 400:
        response_400 = OAuthErrorResponse.from_dict(response.json())

        return response_400

    if response.status_code == 503:
        response_503 = OAuthErrorResponse.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Any | OAuthErrorResponse]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    response_type: AuthorizeMcpOAuthResponseType,
    client_id: str,
    redirect_uri: str,
    code_challenge: str,
    code_challenge_method: AuthorizeMcpOAuthCodeChallengeMethod,
    state: str | Unset = UNSET,
    scope: str | Unset = UNSET,
    resource: str | Unset = UNSET,
) -> Response[Any | OAuthErrorResponse]:
    """Start an AI app's sign-in (OAuth 2.1 authorization endpoint).

     Validates the client (a registered `zoc_…` id, or a Client ID Metadata Document URL), the exact
    redirect URI and the PKCE S256 challenge, then redirects the browser to the dashboard consent page.
    A bad client or redirect URI is answered here with `400` and is never redirected (no open
    redirector); every other error goes back to the client's redirect URI with `error`, `state` and
    `iss`. Unauthenticated (the consent page signs the person in).

    Args:
        response_type (AuthorizeMcpOAuthResponseType):
        client_id (str):
        redirect_uri (str):
        code_challenge (str):
        code_challenge_method (AuthorizeMcpOAuthCodeChallengeMethod):
        state (str | Unset):
        scope (str | Unset):
        resource (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | OAuthErrorResponse]
    """

    kwargs = _get_kwargs(
        response_type=response_type,
        client_id=client_id,
        redirect_uri=redirect_uri,
        code_challenge=code_challenge,
        code_challenge_method=code_challenge_method,
        state=state,
        scope=scope,
        resource=resource,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    response_type: AuthorizeMcpOAuthResponseType,
    client_id: str,
    redirect_uri: str,
    code_challenge: str,
    code_challenge_method: AuthorizeMcpOAuthCodeChallengeMethod,
    state: str | Unset = UNSET,
    scope: str | Unset = UNSET,
    resource: str | Unset = UNSET,
) -> Any | OAuthErrorResponse | None:
    """Start an AI app's sign-in (OAuth 2.1 authorization endpoint).

     Validates the client (a registered `zoc_…` id, or a Client ID Metadata Document URL), the exact
    redirect URI and the PKCE S256 challenge, then redirects the browser to the dashboard consent page.
    A bad client or redirect URI is answered here with `400` and is never redirected (no open
    redirector); every other error goes back to the client's redirect URI with `error`, `state` and
    `iss`. Unauthenticated (the consent page signs the person in).

    Args:
        response_type (AuthorizeMcpOAuthResponseType):
        client_id (str):
        redirect_uri (str):
        code_challenge (str):
        code_challenge_method (AuthorizeMcpOAuthCodeChallengeMethod):
        state (str | Unset):
        scope (str | Unset):
        resource (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | OAuthErrorResponse
    """

    return sync_detailed(
        client=client,
        response_type=response_type,
        client_id=client_id,
        redirect_uri=redirect_uri,
        code_challenge=code_challenge,
        code_challenge_method=code_challenge_method,
        state=state,
        scope=scope,
        resource=resource,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    response_type: AuthorizeMcpOAuthResponseType,
    client_id: str,
    redirect_uri: str,
    code_challenge: str,
    code_challenge_method: AuthorizeMcpOAuthCodeChallengeMethod,
    state: str | Unset = UNSET,
    scope: str | Unset = UNSET,
    resource: str | Unset = UNSET,
) -> Response[Any | OAuthErrorResponse]:
    """Start an AI app's sign-in (OAuth 2.1 authorization endpoint).

     Validates the client (a registered `zoc_…` id, or a Client ID Metadata Document URL), the exact
    redirect URI and the PKCE S256 challenge, then redirects the browser to the dashboard consent page.
    A bad client or redirect URI is answered here with `400` and is never redirected (no open
    redirector); every other error goes back to the client's redirect URI with `error`, `state` and
    `iss`. Unauthenticated (the consent page signs the person in).

    Args:
        response_type (AuthorizeMcpOAuthResponseType):
        client_id (str):
        redirect_uri (str):
        code_challenge (str):
        code_challenge_method (AuthorizeMcpOAuthCodeChallengeMethod):
        state (str | Unset):
        scope (str | Unset):
        resource (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | OAuthErrorResponse]
    """

    kwargs = _get_kwargs(
        response_type=response_type,
        client_id=client_id,
        redirect_uri=redirect_uri,
        code_challenge=code_challenge,
        code_challenge_method=code_challenge_method,
        state=state,
        scope=scope,
        resource=resource,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    response_type: AuthorizeMcpOAuthResponseType,
    client_id: str,
    redirect_uri: str,
    code_challenge: str,
    code_challenge_method: AuthorizeMcpOAuthCodeChallengeMethod,
    state: str | Unset = UNSET,
    scope: str | Unset = UNSET,
    resource: str | Unset = UNSET,
) -> Any | OAuthErrorResponse | None:
    """Start an AI app's sign-in (OAuth 2.1 authorization endpoint).

     Validates the client (a registered `zoc_…` id, or a Client ID Metadata Document URL), the exact
    redirect URI and the PKCE S256 challenge, then redirects the browser to the dashboard consent page.
    A bad client or redirect URI is answered here with `400` and is never redirected (no open
    redirector); every other error goes back to the client's redirect URI with `error`, `state` and
    `iss`. Unauthenticated (the consent page signs the person in).

    Args:
        response_type (AuthorizeMcpOAuthResponseType):
        client_id (str):
        redirect_uri (str):
        code_challenge (str):
        code_challenge_method (AuthorizeMcpOAuthCodeChallengeMethod):
        state (str | Unset):
        scope (str | Unset):
        resource (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | OAuthErrorResponse
    """

    return (
        await asyncio_detailed(
            client=client,
            response_type=response_type,
            client_id=client_id,
            redirect_uri=redirect_uri,
            code_challenge=code_challenge,
            code_challenge_method=code_challenge_method,
            state=state,
            scope=scope,
            resource=resource,
        )
    ).parsed
