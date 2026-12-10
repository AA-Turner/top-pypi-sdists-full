from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.sso_discover_request import SsoDiscoverRequest
from ...models.sso_discover_result import SsoDiscoverResult
from ...types import Response


def _get_kwargs(
    *,
    body: SsoDiscoverRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/public/sso/discover",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SsoDiscoverResult | None:
    if response.status_code == 200:
        response_200 = SsoDiscoverResult.from_dict(response.json())

        return response_200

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
) -> Response[Error | SsoDiscoverResult]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SsoDiscoverRequest,
) -> Response[Error | SsoDiscoverResult]:
    """Find the company sign-in for an e-mail address ("Sign in with SSO").

     Unauthenticated, throttled per trusted client (`sso_discover`, 30/hour). `idp_hint` is the org's
    provider alias when the address's domain is VERIFIED by an org (DAY-1022) whose SSO is ENABLED
    (DAY-1005); the dashboard then sends the person to `/?intent=login&idp=<idp_hint>`.

    ⛔ **No enumeration.** Every other address (unclaimed domain, pending claim, SSO off) gets the
    identical `{"idp_hint": null}`, so the endpoint never says which domains we host or which orgs use
    SSO.

    Args:
        body (SsoDiscoverRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SsoDiscoverResult]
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
    body: SsoDiscoverRequest,
) -> Error | SsoDiscoverResult | None:
    """Find the company sign-in for an e-mail address ("Sign in with SSO").

     Unauthenticated, throttled per trusted client (`sso_discover`, 30/hour). `idp_hint` is the org's
    provider alias when the address's domain is VERIFIED by an org (DAY-1022) whose SSO is ENABLED
    (DAY-1005); the dashboard then sends the person to `/?intent=login&idp=<idp_hint>`.

    ⛔ **No enumeration.** Every other address (unclaimed domain, pending claim, SSO off) gets the
    identical `{"idp_hint": null}`, so the endpoint never says which domains we host or which orgs use
    SSO.

    Args:
        body (SsoDiscoverRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SsoDiscoverResult
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SsoDiscoverRequest,
) -> Response[Error | SsoDiscoverResult]:
    """Find the company sign-in for an e-mail address ("Sign in with SSO").

     Unauthenticated, throttled per trusted client (`sso_discover`, 30/hour). `idp_hint` is the org's
    provider alias when the address's domain is VERIFIED by an org (DAY-1022) whose SSO is ENABLED
    (DAY-1005); the dashboard then sends the person to `/?intent=login&idp=<idp_hint>`.

    ⛔ **No enumeration.** Every other address (unclaimed domain, pending claim, SSO off) gets the
    identical `{"idp_hint": null}`, so the endpoint never says which domains we host or which orgs use
    SSO.

    Args:
        body (SsoDiscoverRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SsoDiscoverResult]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: SsoDiscoverRequest,
) -> Error | SsoDiscoverResult | None:
    """Find the company sign-in for an e-mail address ("Sign in with SSO").

     Unauthenticated, throttled per trusted client (`sso_discover`, 30/hour). `idp_hint` is the org's
    provider alias when the address's domain is VERIFIED by an org (DAY-1022) whose SSO is ENABLED
    (DAY-1005); the dashboard then sends the person to `/?intent=login&idp=<idp_hint>`.

    ⛔ **No enumeration.** Every other address (unclaimed domain, pending claim, SSO off) gets the
    identical `{"idp_hint": null}`, so the endpoint never says which domains we host or which orgs use
    SSO.

    Args:
        body (SsoDiscoverRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SsoDiscoverResult
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
