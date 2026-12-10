from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.sso_join_result import SsoJoinResult
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/me/sso-join",
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SsoJoinResult | None:
    if response.status_code == 200:
        response_200 = SsoJoinResult.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SsoJoinResult]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SsoJoinResult]:
    """Join the org whose company identity provider you just signed in through.

     For a person whose account already existed: after a sign-in through an org's SAML provider, this
    adds them to that org at `read_only` (an owner promotes them from Members). Three proofs, each from
    its own source: the address is the account's verified one; its domain is VERIFIED by exactly one org
    (DAY-1022) whose SSO is ENABLED; and Keycloak has linked this person to that org's provider (the
    sign-in really went through the company IdP). Otherwise `org_id` is null and nothing changes.
    Idempotent. An API key or an impersonating operator always gets `org_id: null`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SsoJoinResult]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | SsoJoinResult | None:
    """Join the org whose company identity provider you just signed in through.

     For a person whose account already existed: after a sign-in through an org's SAML provider, this
    adds them to that org at `read_only` (an owner promotes them from Members). Three proofs, each from
    its own source: the address is the account's verified one; its domain is VERIFIED by exactly one org
    (DAY-1022) whose SSO is ENABLED; and Keycloak has linked this person to that org's provider (the
    sign-in really went through the company IdP). Otherwise `org_id` is null and nothing changes.
    Idempotent. An API key or an impersonating operator always gets `org_id: null`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SsoJoinResult
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SsoJoinResult]:
    """Join the org whose company identity provider you just signed in through.

     For a person whose account already existed: after a sign-in through an org's SAML provider, this
    adds them to that org at `read_only` (an owner promotes them from Members). Three proofs, each from
    its own source: the address is the account's verified one; its domain is VERIFIED by exactly one org
    (DAY-1022) whose SSO is ENABLED; and Keycloak has linked this person to that org's provider (the
    sign-in really went through the company IdP). Otherwise `org_id` is null and nothing changes.
    Idempotent. An API key or an impersonating operator always gets `org_id: null`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SsoJoinResult]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | SsoJoinResult | None:
    """Join the org whose company identity provider you just signed in through.

     For a person whose account already existed: after a sign-in through an org's SAML provider, this
    adds them to that org at `read_only` (an owner promotes them from Members). Three proofs, each from
    its own source: the address is the account's verified one; its domain is VERIFIED by exactly one org
    (DAY-1022) whose SSO is ENABLED; and Keycloak has linked this person to that org's provider (the
    sign-in really went through the company IdP). Otherwise `org_id` is null and nothing changes.
    Idempotent. An API key or an impersonating operator always gets `org_id: null`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SsoJoinResult
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
