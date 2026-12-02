from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.me_sign_in_security import MeSignInSecurity
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/me/sign-in-security",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MeSignInSecurity | None:
    if response.status_code == 200:
        response_200 = MeSignInSecurity.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | MeSignInSecurity]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | MeSignInSecurity]:
    """Whether this person has a second sign-in step (authenticator app or passkey).

     P1-059. Read from the identity provider (never changed here) and cached per person. `checked` is
    false when the identity provider could not be asked; the dashboard then shows nothing. `nudge` is
    true only when `checked`, there is no second step, and one of the person's own organisations has a
    site or a paid invoice (a prompt after first value, never a wall). An API key or an impersonating
    operator gets 403.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MeSignInSecurity]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | MeSignInSecurity | None:
    """Whether this person has a second sign-in step (authenticator app or passkey).

     P1-059. Read from the identity provider (never changed here) and cached per person. `checked` is
    false when the identity provider could not be asked; the dashboard then shows nothing. `nudge` is
    true only when `checked`, there is no second step, and one of the person's own organisations has a
    site or a paid invoice (a prompt after first value, never a wall). An API key or an impersonating
    operator gets 403.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MeSignInSecurity
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | MeSignInSecurity]:
    """Whether this person has a second sign-in step (authenticator app or passkey).

     P1-059. Read from the identity provider (never changed here) and cached per person. `checked` is
    false when the identity provider could not be asked; the dashboard then shows nothing. `nudge` is
    true only when `checked`, there is no second step, and one of the person's own organisations has a
    site or a paid invoice (a prompt after first value, never a wall). An API key or an impersonating
    operator gets 403.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MeSignInSecurity]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | MeSignInSecurity | None:
    """Whether this person has a second sign-in step (authenticator app or passkey).

     P1-059. Read from the identity provider (never changed here) and cached per person. `checked` is
    false when the identity provider could not be asked; the dashboard then shows nothing. `nudge` is
    true only when `checked`, there is no second step, and one of the person's own organisations has a
    site or a paid invoice (a prompt after first value, never a wall). An API key or an impersonating
    operator gets 403.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MeSignInSecurity
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
