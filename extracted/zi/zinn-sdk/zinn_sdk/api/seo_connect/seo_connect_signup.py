from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.plugin_support_discarded import PluginSupportDiscarded
from ...models.seo_connect_signup_input import SeoConnectSignupInput
from ...models.seo_connect_signup_result import SeoConnectSignupResult
from ...types import Response


def _get_kwargs(
    *,
    body: SeoConnectSignupInput,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/seo-connect/signup",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PluginSupportDiscarded | SeoConnectSignupResult | None:
    if response.status_code == 201:
        response_201 = SeoConnectSignupResult.from_dict(response.json())

        return response_201

    if response.status_code == 202:
        response_202 = PluginSupportDiscarded.from_dict(response.json())

        return response_202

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
) -> Response[Error | PluginSupportDiscarded | SeoConnectSignupResult]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SeoConnectSignupInput,
) -> Response[Error | PluginSupportDiscarded | SeoConnectSignupResult]:
    """Create a Zinn® account from inside the plugin, and start connecting the site.

     The "I have no account" door (owner, round 2). For a NEW address it creates the account the way
    every other door does (Keycloak identity with no password, organization, owner membership, audit
    row) and e-mails a set-password-and-verify link in the person's language; the pending request is
    bound to the new organization and `exchangeSeoConnect` releases the token once the person has signed
    in with the verified address — they can also approve it explicitly on the verification page.

    ⛔ For an address that already has an account nothing is created or bound: `account` is `exists` and
    the person approves the request signed in. That answer reveals that an account exists, exactly as
    guest checkout's `next: "login"` does, and is budgeted for the same reason: 10/hour per IP and
    3/hour per address (fail-closed). A filled `website` honeypot answers `202` and creates nothing.
    Requests from this door last 24 hours (the e-mailed link's lifetime).

    Args:
        body (SeoConnectSignupInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PluginSupportDiscarded | SeoConnectSignupResult]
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
    body: SeoConnectSignupInput,
) -> Error | PluginSupportDiscarded | SeoConnectSignupResult | None:
    """Create a Zinn® account from inside the plugin, and start connecting the site.

     The "I have no account" door (owner, round 2). For a NEW address it creates the account the way
    every other door does (Keycloak identity with no password, organization, owner membership, audit
    row) and e-mails a set-password-and-verify link in the person's language; the pending request is
    bound to the new organization and `exchangeSeoConnect` releases the token once the person has signed
    in with the verified address — they can also approve it explicitly on the verification page.

    ⛔ For an address that already has an account nothing is created or bound: `account` is `exists` and
    the person approves the request signed in. That answer reveals that an account exists, exactly as
    guest checkout's `next: "login"` does, and is budgeted for the same reason: 10/hour per IP and
    3/hour per address (fail-closed). A filled `website` honeypot answers `202` and creates nothing.
    Requests from this door last 24 hours (the e-mailed link's lifetime).

    Args:
        body (SeoConnectSignupInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PluginSupportDiscarded | SeoConnectSignupResult
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SeoConnectSignupInput,
) -> Response[Error | PluginSupportDiscarded | SeoConnectSignupResult]:
    """Create a Zinn® account from inside the plugin, and start connecting the site.

     The "I have no account" door (owner, round 2). For a NEW address it creates the account the way
    every other door does (Keycloak identity with no password, organization, owner membership, audit
    row) and e-mails a set-password-and-verify link in the person's language; the pending request is
    bound to the new organization and `exchangeSeoConnect` releases the token once the person has signed
    in with the verified address — they can also approve it explicitly on the verification page.

    ⛔ For an address that already has an account nothing is created or bound: `account` is `exists` and
    the person approves the request signed in. That answer reveals that an account exists, exactly as
    guest checkout's `next: "login"` does, and is budgeted for the same reason: 10/hour per IP and
    3/hour per address (fail-closed). A filled `website` honeypot answers `202` and creates nothing.
    Requests from this door last 24 hours (the e-mailed link's lifetime).

    Args:
        body (SeoConnectSignupInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PluginSupportDiscarded | SeoConnectSignupResult]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: SeoConnectSignupInput,
) -> Error | PluginSupportDiscarded | SeoConnectSignupResult | None:
    """Create a Zinn® account from inside the plugin, and start connecting the site.

     The "I have no account" door (owner, round 2). For a NEW address it creates the account the way
    every other door does (Keycloak identity with no password, organization, owner membership, audit
    row) and e-mails a set-password-and-verify link in the person's language; the pending request is
    bound to the new organization and `exchangeSeoConnect` releases the token once the person has signed
    in with the verified address — they can also approve it explicitly on the verification page.

    ⛔ For an address that already has an account nothing is created or bound: `account` is `exists` and
    the person approves the request signed in. That answer reveals that an account exists, exactly as
    guest checkout's `next: "login"` does, and is budgeted for the same reason: 10/hour per IP and
    3/hour per address (fail-closed). A filled `website` honeypot answers `202` and creates nothing.
    Requests from this door last 24 hours (the e-mailed link's lifetime).

    Args:
        body (SeoConnectSignupInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PluginSupportDiscarded | SeoConnectSignupResult
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
