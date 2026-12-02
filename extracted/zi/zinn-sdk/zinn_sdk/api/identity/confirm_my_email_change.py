from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.confirm_my_email_change_body import ConfirmMyEmailChangeBody
from ...models.error import Error
from ...models.me_email_state import MeEmailState
from ...types import Response


def _get_kwargs(
    *,
    body: ConfirmMyEmailChangeBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/me/email/change/confirm",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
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
    body: ConfirmMyEmailChangeBody,
) -> Response[Error | MeEmailState]:
    """Move this person's account to the new address, with the code mailed to it.

     Proves the code, then writes the address to the identity provider (the sign-in name follows) and to
    the account every notification is sent to, marked verified. A ticket is spent once the address
    moves; five wrong codes spend it too. Audited as `account.email_changed`.

    Args:
        body (ConfirmMyEmailChangeBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MeEmailState]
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
    body: ConfirmMyEmailChangeBody,
) -> Error | MeEmailState | None:
    """Move this person's account to the new address, with the code mailed to it.

     Proves the code, then writes the address to the identity provider (the sign-in name follows) and to
    the account every notification is sent to, marked verified. A ticket is spent once the address
    moves; five wrong codes spend it too. Audited as `account.email_changed`.

    Args:
        body (ConfirmMyEmailChangeBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MeEmailState
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ConfirmMyEmailChangeBody,
) -> Response[Error | MeEmailState]:
    """Move this person's account to the new address, with the code mailed to it.

     Proves the code, then writes the address to the identity provider (the sign-in name follows) and to
    the account every notification is sent to, marked verified. A ticket is spent once the address
    moves; five wrong codes spend it too. Audited as `account.email_changed`.

    Args:
        body (ConfirmMyEmailChangeBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MeEmailState]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: ConfirmMyEmailChangeBody,
) -> Error | MeEmailState | None:
    """Move this person's account to the new address, with the code mailed to it.

     Proves the code, then writes the address to the identity provider (the sign-in name follows) and to
    the account every notification is sent to, marked verified. A ticket is spent once the address
    moves; five wrong codes spend it too. Audited as `account.email_changed`.

    Args:
        body (ConfirmMyEmailChangeBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MeEmailState
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
