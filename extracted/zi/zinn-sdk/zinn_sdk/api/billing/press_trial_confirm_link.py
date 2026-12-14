from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    token: str,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/public/trial-confirm/{token}".format(
            token=quote(str(token), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Any | Error | None:
    if response.status_code == 302:
        response_302 = cast(Any, None)
        return response_302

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
    token: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Any | Error]:
    """The button of the trial confirm mail for an account whose password was chosen at checkout.
    Unauthenticated.

     ONBOARDFIX r25. ⛔ **No authentication.** The signed token (30 days) names one user and can do one
    thing: ask the identity provider to e-mail that account's own address its secure set-a-password-and-
    confirm link, at most once per person per 10 minutes. Always a `302`: to the public site's "check
    your inbox" page in the person's locale (`/confirm-email-sent`, `?state=retry` when the mail could
    not be requested, `?state=expired` for a bad or expired token), or to the dashboard when the address
    is already confirmed. It never signs anybody in and never marks the address confirmed.

    Args:
        token (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
    """

    kwargs = _get_kwargs(
        token=token,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    token: str,
    *,
    client: AuthenticatedClient | Client,
) -> Any | Error | None:
    """The button of the trial confirm mail for an account whose password was chosen at checkout.
    Unauthenticated.

     ONBOARDFIX r25. ⛔ **No authentication.** The signed token (30 days) names one user and can do one
    thing: ask the identity provider to e-mail that account's own address its secure set-a-password-and-
    confirm link, at most once per person per 10 minutes. Always a `302`: to the public site's "check
    your inbox" page in the person's locale (`/confirm-email-sent`, `?state=retry` when the mail could
    not be requested, `?state=expired` for a bad or expired token), or to the dashboard when the address
    is already confirmed. It never signs anybody in and never marks the address confirmed.

    Args:
        token (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return sync_detailed(
        token=token,
        client=client,
    ).parsed


async def asyncio_detailed(
    token: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Any | Error]:
    """The button of the trial confirm mail for an account whose password was chosen at checkout.
    Unauthenticated.

     ONBOARDFIX r25. ⛔ **No authentication.** The signed token (30 days) names one user and can do one
    thing: ask the identity provider to e-mail that account's own address its secure set-a-password-and-
    confirm link, at most once per person per 10 minutes. Always a `302`: to the public site's "check
    your inbox" page in the person's locale (`/confirm-email-sent`, `?state=retry` when the mail could
    not be requested, `?state=expired` for a bad or expired token), or to the dashboard when the address
    is already confirmed. It never signs anybody in and never marks the address confirmed.

    Args:
        token (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
    """

    kwargs = _get_kwargs(
        token=token,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    token: str,
    *,
    client: AuthenticatedClient | Client,
) -> Any | Error | None:
    """The button of the trial confirm mail for an account whose password was chosen at checkout.
    Unauthenticated.

     ONBOARDFIX r25. ⛔ **No authentication.** The signed token (30 days) names one user and can do one
    thing: ask the identity provider to e-mail that account's own address its secure set-a-password-and-
    confirm link, at most once per person per 10 minutes. Always a `302`: to the public site's "check
    your inbox" page in the person's locale (`/confirm-email-sent`, `?state=retry` when the mail could
    not be requested, `?state=expired` for a bad or expired token), or to the dashboard when the address
    is already confirmed. It never signs anybody in and never marks the address confirmed.

    Args:
        token (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return (
        await asyncio_detailed(
            token=token,
            client=client,
        )
    ).parsed
