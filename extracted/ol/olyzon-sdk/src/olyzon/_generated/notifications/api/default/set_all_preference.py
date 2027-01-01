from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.forbidden import Forbidden
from ...models.invalid_request import InvalidRequest
from ...models.not_found import NotFound
from ...models.preference_change import PreferenceChange
from ...models.preference_setting import PreferenceSetting
from ...models.relationship import Relationship
from ...models.server_error import ServerError
from ...models.unauthorized import Unauthorized
from ...types import UNSET, Response


def _get_kwargs(
    relationship: Relationship,
    *,
    body: PreferenceChange,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/preferences/all/{relationship}".format(
            relationship=quote(str(relationship), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Forbidden | InvalidRequest | NotFound | PreferenceSetting | ServerError | Unauthorized | None:
    if response.status_code == 200:
        response_200 = PreferenceSetting.from_dict(response.json())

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
) -> Response[
    Forbidden | InvalidRequest | NotFound | PreferenceSetting | ServerError | Unauthorized
]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    relationship: Relationship,
    *,
    client: AuthenticatedClient | Client,
    body: PreferenceChange,
) -> Response[
    Forbidden | InvalidRequest | NotFound | PreferenceSetting | ServerError | Unauthorized
]:
    """Sets the person's mode for every type and a relationship: `member: none`
    is "nothing about what I did not create". A type that does not allow it
    (a critical one, for `none`) keeps its next setting.

    Args:
        relationship (Relationship): Why a person is in a notification's audience, strongest
            first: `owner`
            and `requester` are stated by the sender, `member` is everyone else.
        body (PreferenceChange): A setting's new mode.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Forbidden | InvalidRequest | NotFound | PreferenceSetting | ServerError | Unauthorized]
    """

    kwargs = _get_kwargs(
        relationship=relationship,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    relationship: Relationship,
    *,
    client: AuthenticatedClient | Client,
    body: PreferenceChange,
) -> Forbidden | InvalidRequest | NotFound | PreferenceSetting | ServerError | Unauthorized | None:
    """Sets the person's mode for every type and a relationship: `member: none`
    is "nothing about what I did not create". A type that does not allow it
    (a critical one, for `none`) keeps its next setting.

    Args:
        relationship (Relationship): Why a person is in a notification's audience, strongest
            first: `owner`
            and `requester` are stated by the sender, `member` is everyone else.
        body (PreferenceChange): A setting's new mode.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Forbidden | InvalidRequest | NotFound | PreferenceSetting | ServerError | Unauthorized
    """

    return sync_detailed(
        relationship=relationship,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    relationship: Relationship,
    *,
    client: AuthenticatedClient | Client,
    body: PreferenceChange,
) -> Response[
    Forbidden | InvalidRequest | NotFound | PreferenceSetting | ServerError | Unauthorized
]:
    """Sets the person's mode for every type and a relationship: `member: none`
    is "nothing about what I did not create". A type that does not allow it
    (a critical one, for `none`) keeps its next setting.

    Args:
        relationship (Relationship): Why a person is in a notification's audience, strongest
            first: `owner`
            and `requester` are stated by the sender, `member` is everyone else.
        body (PreferenceChange): A setting's new mode.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Forbidden | InvalidRequest | NotFound | PreferenceSetting | ServerError | Unauthorized]
    """

    kwargs = _get_kwargs(
        relationship=relationship,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    relationship: Relationship,
    *,
    client: AuthenticatedClient | Client,
    body: PreferenceChange,
) -> Forbidden | InvalidRequest | NotFound | PreferenceSetting | ServerError | Unauthorized | None:
    """Sets the person's mode for every type and a relationship: `member: none`
    is "nothing about what I did not create". A type that does not allow it
    (a critical one, for `none`) keeps its next setting.

    Args:
        relationship (Relationship): Why a person is in a notification's audience, strongest
            first: `owner`
            and `requester` are stated by the sender, `member` is everyone else.
        body (PreferenceChange): A setting's new mode.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Forbidden | InvalidRequest | NotFound | PreferenceSetting | ServerError | Unauthorized
    """

    return (
        await asyncio_detailed(
            relationship=relationship,
            client=client,
            body=body,
        )
    ).parsed
