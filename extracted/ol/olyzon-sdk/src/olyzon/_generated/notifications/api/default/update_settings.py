from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.forbidden import Forbidden
from ...models.invalid_request import InvalidRequest
from ...models.not_found import NotFound
from ...models.person_settings import PersonSettings
from ...models.server_error import ServerError
from ...models.settings_changes import SettingsChanges
from ...models.unauthorized import Unauthorized
from ...types import UNSET, Response


def _get_kwargs(
    *,
    body: SettingsChanges,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/settings",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Forbidden | InvalidRequest | NotFound | PersonSettings | ServerError | Unauthorized | None:
    if response.status_code == 200:
        response_200 = PersonSettings.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = InvalidRequest.from_dict(response.json())

        return response_400

    if response.status_code == 401:
        response_401 = Unauthorized.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Forbidden.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = NotFound.from_dict(response.json())

        return response_404

    if response.status_code == 500:
        response_500 = ServerError.from_dict(response.json())

        return response_500

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[Forbidden | InvalidRequest | NotFound | PersonSettings | ServerError | Unauthorized]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SettingsChanges,
) -> Response[Forbidden | InvalidRequest | NotFound | PersonSettings | ServerError | Unauthorized]:
    """Changes the person's settings in the session's workspace. The last change wins.

    Args:
        body (SettingsChanges): Changes to the person's settings: only the fields given change, at
            least
            one. `null` removes the time zone or the quiet hours; quiet hours need a
            time zone.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Forbidden | InvalidRequest | NotFound | PersonSettings | ServerError | Unauthorized]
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
    body: SettingsChanges,
) -> Forbidden | InvalidRequest | NotFound | PersonSettings | ServerError | Unauthorized | None:
    """Changes the person's settings in the session's workspace. The last change wins.

    Args:
        body (SettingsChanges): Changes to the person's settings: only the fields given change, at
            least
            one. `null` removes the time zone or the quiet hours; quiet hours need a
            time zone.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Forbidden | InvalidRequest | NotFound | PersonSettings | ServerError | Unauthorized
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SettingsChanges,
) -> Response[Forbidden | InvalidRequest | NotFound | PersonSettings | ServerError | Unauthorized]:
    """Changes the person's settings in the session's workspace. The last change wins.

    Args:
        body (SettingsChanges): Changes to the person's settings: only the fields given change, at
            least
            one. `null` removes the time zone or the quiet hours; quiet hours need a
            time zone.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Forbidden | InvalidRequest | NotFound | PersonSettings | ServerError | Unauthorized]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: SettingsChanges,
) -> Forbidden | InvalidRequest | NotFound | PersonSettings | ServerError | Unauthorized | None:
    """Changes the person's settings in the session's workspace. The last change wins.

    Args:
        body (SettingsChanges): Changes to the person's settings: only the fields given change, at
            least
            one. `null` removes the time zone or the quiet hours; quiet hours need a
            time zone.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Forbidden | InvalidRequest | NotFound | PersonSettings | ServerError | Unauthorized
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
