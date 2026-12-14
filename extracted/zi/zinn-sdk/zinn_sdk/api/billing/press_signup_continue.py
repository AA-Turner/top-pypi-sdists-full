from http import HTTPStatus
from typing import Any, cast

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.press_signup_continue_body import PressSignupContinueBody
from ...types import Response


def _get_kwargs(
    *,
    body: PressSignupContinueBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/public/signup-continue",
    }

    _kwargs["data"] = body.to_dict()
    headers["Content-Type"] = "application/x-www-form-urlencoded"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Any | Error | None:
    if response.status_code == 303:
        response_303 = cast(Any, None)
        return response_303

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Any | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PressSignupContinueBody,
) -> Response[Any | Error]:
    """The one-press Continue of the trial confirm mail (sign-up Option 1). Unauthenticated.

     Owner order 2026-12-14. ⛔ **No authentication.** A plain HTML form POST from the public site's
    `/confirm-email?t=<token>` page; the signed token (14 days) names one user and the address it was
    mailed to. While that address is unconfirmed it mints a one-use sign-in link that confirms the
    address and lands the person on their trial signed in, and answers `303` to it. A mail scanner only
    GETs the page, so it never burns the link. KCEMAIL-LOCK: an account holding a password chosen before
    the confirm gets the identity provider's secure set-a-password mail instead (at most once per 10
    minutes) and the "check your inbox" page. Already confirmed: `303` to the dashboard. A bad or
    expired token, or an address changed since the mail: `303` to `/confirm-email-sent?state=expired`.

    Args:
        body (PressSignupContinueBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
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
    body: PressSignupContinueBody,
) -> Any | Error | None:
    """The one-press Continue of the trial confirm mail (sign-up Option 1). Unauthenticated.

     Owner order 2026-12-14. ⛔ **No authentication.** A plain HTML form POST from the public site's
    `/confirm-email?t=<token>` page; the signed token (14 days) names one user and the address it was
    mailed to. While that address is unconfirmed it mints a one-use sign-in link that confirms the
    address and lands the person on their trial signed in, and answers `303` to it. A mail scanner only
    GETs the page, so it never burns the link. KCEMAIL-LOCK: an account holding a password chosen before
    the confirm gets the identity provider's secure set-a-password mail instead (at most once per 10
    minutes) and the "check your inbox" page. Already confirmed: `303` to the dashboard. A bad or
    expired token, or an address changed since the mail: `303` to `/confirm-email-sent?state=expired`.

    Args:
        body (PressSignupContinueBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PressSignupContinueBody,
) -> Response[Any | Error]:
    """The one-press Continue of the trial confirm mail (sign-up Option 1). Unauthenticated.

     Owner order 2026-12-14. ⛔ **No authentication.** A plain HTML form POST from the public site's
    `/confirm-email?t=<token>` page; the signed token (14 days) names one user and the address it was
    mailed to. While that address is unconfirmed it mints a one-use sign-in link that confirms the
    address and lands the person on their trial signed in, and answers `303` to it. A mail scanner only
    GETs the page, so it never burns the link. KCEMAIL-LOCK: an account holding a password chosen before
    the confirm gets the identity provider's secure set-a-password mail instead (at most once per 10
    minutes) and the "check your inbox" page. Already confirmed: `303` to the dashboard. A bad or
    expired token, or an address changed since the mail: `303` to `/confirm-email-sent?state=expired`.

    Args:
        body (PressSignupContinueBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: PressSignupContinueBody,
) -> Any | Error | None:
    """The one-press Continue of the trial confirm mail (sign-up Option 1). Unauthenticated.

     Owner order 2026-12-14. ⛔ **No authentication.** A plain HTML form POST from the public site's
    `/confirm-email?t=<token>` page; the signed token (14 days) names one user and the address it was
    mailed to. While that address is unconfirmed it mints a one-use sign-in link that confirms the
    address and lands the person on their trial signed in, and answers `303` to it. A mail scanner only
    GETs the page, so it never burns the link. KCEMAIL-LOCK: an account holding a password chosen before
    the confirm gets the identity provider's secure set-a-password mail instead (at most once per 10
    minutes) and the "check your inbox" page. Already confirmed: `303` to the dashboard. A bad or
    expired token, or an address changed since the mail: `303` to `/confirm-email-sent?state=expired`.

    Args:
        body (PressSignupContinueBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
