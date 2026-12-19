from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.signup_accepted import SignupAccepted
from ...models.signup_start_request import SignupStartRequest
from ...types import Response


def _get_kwargs(
    *,
    body: SignupStartRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/public/signup",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SignupAccepted | None:
    if response.status_code == 202:
        response_202 = SignupAccepted.from_dict(response.json())

        return response_202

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
) -> Response[Error | SignupAccepted]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SignupStartRequest,
) -> Response[Error | SignupAccepted]:
    """Start an in-app sign-up (no mail is sent).

     Unauthenticated (no permission: the person has no account yet), so it is throttled per trusted
    client (`signup_start`, 10/hour).

    ⚖️ **VERIFYOFF: email verification is removed in full, so NO mail is sent.** A new address gets `202
    {status: ready, token}` and the page goes straight to choosing a password (`completeSignup` with
    that token); the account is created UNVERIFIED. An address that already has an account gets `202
    {status: exists}` and the page offers sign-in. No Keycloak user is created until the password is
    chosen. The bulk/abuse detection below is the guard.

    SIGNUPGATE r2: every request must carry a passing `turnstile_token` (any origin) or it is refused
    `422` before the address is looked up, so a bot rotating addresses spends no billed address check.

    A disposable or invalid address is refused with `403 SIGNUP_EMAIL_REFUSED`, the same refusal the
    Keycloak form path gets at its first sign-in. When the address looks like a mistyped domain
    ("gamil.com") the refusal also carries `details[0] = {field: email, code: EMAIL_POSSIBLE_TYPO,
    suggestion}` (EMAILTYPO).

    ZSOCIAL r84 (ledger row 347): a request from a product site's OWN sign-up form (`Origin`
    zinnsocial.com) passes the main trial form's two gates first: the refund tick (`422
    REFUND_TERMS_REQUIRED`) and the Turnstile human check (`422`).

    Args:
        body (SignupStartRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SignupAccepted]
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
    body: SignupStartRequest,
) -> Error | SignupAccepted | None:
    """Start an in-app sign-up (no mail is sent).

     Unauthenticated (no permission: the person has no account yet), so it is throttled per trusted
    client (`signup_start`, 10/hour).

    ⚖️ **VERIFYOFF: email verification is removed in full, so NO mail is sent.** A new address gets `202
    {status: ready, token}` and the page goes straight to choosing a password (`completeSignup` with
    that token); the account is created UNVERIFIED. An address that already has an account gets `202
    {status: exists}` and the page offers sign-in. No Keycloak user is created until the password is
    chosen. The bulk/abuse detection below is the guard.

    SIGNUPGATE r2: every request must carry a passing `turnstile_token` (any origin) or it is refused
    `422` before the address is looked up, so a bot rotating addresses spends no billed address check.

    A disposable or invalid address is refused with `403 SIGNUP_EMAIL_REFUSED`, the same refusal the
    Keycloak form path gets at its first sign-in. When the address looks like a mistyped domain
    ("gamil.com") the refusal also carries `details[0] = {field: email, code: EMAIL_POSSIBLE_TYPO,
    suggestion}` (EMAILTYPO).

    ZSOCIAL r84 (ledger row 347): a request from a product site's OWN sign-up form (`Origin`
    zinnsocial.com) passes the main trial form's two gates first: the refund tick (`422
    REFUND_TERMS_REQUIRED`) and the Turnstile human check (`422`).

    Args:
        body (SignupStartRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SignupAccepted
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SignupStartRequest,
) -> Response[Error | SignupAccepted]:
    """Start an in-app sign-up (no mail is sent).

     Unauthenticated (no permission: the person has no account yet), so it is throttled per trusted
    client (`signup_start`, 10/hour).

    ⚖️ **VERIFYOFF: email verification is removed in full, so NO mail is sent.** A new address gets `202
    {status: ready, token}` and the page goes straight to choosing a password (`completeSignup` with
    that token); the account is created UNVERIFIED. An address that already has an account gets `202
    {status: exists}` and the page offers sign-in. No Keycloak user is created until the password is
    chosen. The bulk/abuse detection below is the guard.

    SIGNUPGATE r2: every request must carry a passing `turnstile_token` (any origin) or it is refused
    `422` before the address is looked up, so a bot rotating addresses spends no billed address check.

    A disposable or invalid address is refused with `403 SIGNUP_EMAIL_REFUSED`, the same refusal the
    Keycloak form path gets at its first sign-in. When the address looks like a mistyped domain
    ("gamil.com") the refusal also carries `details[0] = {field: email, code: EMAIL_POSSIBLE_TYPO,
    suggestion}` (EMAILTYPO).

    ZSOCIAL r84 (ledger row 347): a request from a product site's OWN sign-up form (`Origin`
    zinnsocial.com) passes the main trial form's two gates first: the refund tick (`422
    REFUND_TERMS_REQUIRED`) and the Turnstile human check (`422`).

    Args:
        body (SignupStartRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SignupAccepted]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: SignupStartRequest,
) -> Error | SignupAccepted | None:
    """Start an in-app sign-up (no mail is sent).

     Unauthenticated (no permission: the person has no account yet), so it is throttled per trusted
    client (`signup_start`, 10/hour).

    ⚖️ **VERIFYOFF: email verification is removed in full, so NO mail is sent.** A new address gets `202
    {status: ready, token}` and the page goes straight to choosing a password (`completeSignup` with
    that token); the account is created UNVERIFIED. An address that already has an account gets `202
    {status: exists}` and the page offers sign-in. No Keycloak user is created until the password is
    chosen. The bulk/abuse detection below is the guard.

    SIGNUPGATE r2: every request must carry a passing `turnstile_token` (any origin) or it is refused
    `422` before the address is looked up, so a bot rotating addresses spends no billed address check.

    A disposable or invalid address is refused with `403 SIGNUP_EMAIL_REFUSED`, the same refusal the
    Keycloak form path gets at its first sign-in. When the address looks like a mistyped domain
    ("gamil.com") the refusal also carries `details[0] = {field: email, code: EMAIL_POSSIBLE_TYPO,
    suggestion}` (EMAILTYPO).

    ZSOCIAL r84 (ledger row 347): a request from a product site's OWN sign-up form (`Origin`
    zinnsocial.com) passes the main trial form's two gates first: the refund tick (`422
    REFUND_TERMS_REQUIRED`) and the Turnstile human check (`422`).

    Args:
        body (SignupStartRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SignupAccepted
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
