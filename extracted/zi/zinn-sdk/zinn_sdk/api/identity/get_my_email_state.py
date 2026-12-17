from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.me_email_state import MeEmailState
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/me/email",
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | MeEmailState | None:
    if response.status_code == 200:
        response_200 = MeEmailState.from_dict(response.json())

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
) -> Response[Error | MeEmailState]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | MeEmailState]:
    """The address we mail this person at, and whether mail to it bounces.

     P1-030. `status` is `bounced` or `complained` when the person's own sign-in address is on the
    platform's undeliverable list or flagged as hard-bouncing (our mail to it is suppressed, so notices
    reach them only in the app; EMAILBOUNCE 2026-12-15: told to the signed-in person even before the
    address is confirmed), `ok` otherwise, and `unverified` when the address is not yet proven theirs
    and does not bounce. `since` is when it was first suppressed. While it bounces, `POST
    /v1/me/email/change` mails its code to the NEW address only. An API key or an impersonating operator
    gets 403.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MeEmailState]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | MeEmailState | None:
    """The address we mail this person at, and whether mail to it bounces.

     P1-030. `status` is `bounced` or `complained` when the person's own sign-in address is on the
    platform's undeliverable list or flagged as hard-bouncing (our mail to it is suppressed, so notices
    reach them only in the app; EMAILBOUNCE 2026-12-15: told to the signed-in person even before the
    address is confirmed), `ok` otherwise, and `unverified` when the address is not yet proven theirs
    and does not bounce. `since` is when it was first suppressed. While it bounces, `POST
    /v1/me/email/change` mails its code to the NEW address only. An API key or an impersonating operator
    gets 403.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MeEmailState
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | MeEmailState]:
    """The address we mail this person at, and whether mail to it bounces.

     P1-030. `status` is `bounced` or `complained` when the person's own sign-in address is on the
    platform's undeliverable list or flagged as hard-bouncing (our mail to it is suppressed, so notices
    reach them only in the app; EMAILBOUNCE 2026-12-15: told to the signed-in person even before the
    address is confirmed), `ok` otherwise, and `unverified` when the address is not yet proven theirs
    and does not bounce. `since` is when it was first suppressed. While it bounces, `POST
    /v1/me/email/change` mails its code to the NEW address only. An API key or an impersonating operator
    gets 403.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MeEmailState]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | MeEmailState | None:
    """The address we mail this person at, and whether mail to it bounces.

     P1-030. `status` is `bounced` or `complained` when the person's own sign-in address is on the
    platform's undeliverable list or flagged as hard-bouncing (our mail to it is suppressed, so notices
    reach them only in the app; EMAILBOUNCE 2026-12-15: told to the signed-in person even before the
    address is confirmed), `ok` otherwise, and `unverified` when the address is not yet proven theirs
    and does not bounce. `since` is when it was first suppressed. While it bounces, `POST
    /v1/me/email/change` mails its code to the NEW address only. An API key or an impersonating operator
    gets 403.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MeEmailState
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
