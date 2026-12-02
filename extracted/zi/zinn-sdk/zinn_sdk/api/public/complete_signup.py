from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.signup_complete_request import SignupCompleteRequest
from ...models.signup_completed import SignupCompleted
from ...types import Response


def _get_kwargs(
    *,
    body: SignupCompleteRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/public/signup/complete",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SignupCompleted | None:
    if response.status_code == 200:
        response_200 = SignupCompleted.from_dict(response.json())

        return response_200

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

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
) -> Response[Error | SignupCompleted]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SignupCompleteRequest,
) -> Response[Error | SignupCompleted]:
    """Choose the password and finish the sign-up.

     docs/576 §9. Unauthenticated (no permission: the token is the credential), throttled per trusted
    client (`signup_token`). A valid, unused link is claimed atomically, the account is created with its
    address already verified, and a single-use sign-in URL (about two minutes) is returned that lands
    the person in the dashboard.

    `409` with `details[0].code` `EXPIRED`, `USED` or `INVALID` for a link that cannot be used; `409
    ACCOUNT_EXISTS` when the address already has a password; `422` with `details[0].field = password`
    when the password policy refuses it (at least 12 characters, not the username, not the address).

    Args:
        body (SignupCompleteRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SignupCompleted]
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
    body: SignupCompleteRequest,
) -> Error | SignupCompleted | None:
    """Choose the password and finish the sign-up.

     docs/576 §9. Unauthenticated (no permission: the token is the credential), throttled per trusted
    client (`signup_token`). A valid, unused link is claimed atomically, the account is created with its
    address already verified, and a single-use sign-in URL (about two minutes) is returned that lands
    the person in the dashboard.

    `409` with `details[0].code` `EXPIRED`, `USED` or `INVALID` for a link that cannot be used; `409
    ACCOUNT_EXISTS` when the address already has a password; `422` with `details[0].field = password`
    when the password policy refuses it (at least 12 characters, not the username, not the address).

    Args:
        body (SignupCompleteRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SignupCompleted
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SignupCompleteRequest,
) -> Response[Error | SignupCompleted]:
    """Choose the password and finish the sign-up.

     docs/576 §9. Unauthenticated (no permission: the token is the credential), throttled per trusted
    client (`signup_token`). A valid, unused link is claimed atomically, the account is created with its
    address already verified, and a single-use sign-in URL (about two minutes) is returned that lands
    the person in the dashboard.

    `409` with `details[0].code` `EXPIRED`, `USED` or `INVALID` for a link that cannot be used; `409
    ACCOUNT_EXISTS` when the address already has a password; `422` with `details[0].field = password`
    when the password policy refuses it (at least 12 characters, not the username, not the address).

    Args:
        body (SignupCompleteRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SignupCompleted]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: SignupCompleteRequest,
) -> Error | SignupCompleted | None:
    """Choose the password and finish the sign-up.

     docs/576 §9. Unauthenticated (no permission: the token is the credential), throttled per trusted
    client (`signup_token`). A valid, unused link is claimed atomically, the account is created with its
    address already verified, and a single-use sign-in URL (about two minutes) is returned that lands
    the person in the dashboard.

    `409` with `details[0].code` `EXPIRED`, `USED` or `INVALID` for a link that cannot be used; `409
    ACCOUNT_EXISTS` when the address already has a password; `422` with `details[0].field = password`
    when the password policy refuses it (at least 12 characters, not the username, not the address).

    Args:
        body (SignupCompleteRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SignupCompleted
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
