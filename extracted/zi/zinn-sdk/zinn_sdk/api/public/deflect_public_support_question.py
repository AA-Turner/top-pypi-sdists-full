from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.public_support_answer import PublicSupportAnswer
from ...models.public_support_deflect_request import PublicSupportDeflectRequest
from ...types import Response


def _get_kwargs(
    *,
    body: PublicSupportDeflectRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/public/support/deflect",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PublicSupportAnswer | None:
    if response.status_code == 200:
        response_200 = PublicSupportAnswer.from_dict(response.json())

        return response_200

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | PublicSupportAnswer]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PublicSupportDeflectRequest,
) -> Response[Error | PublicSupportAnswer]:
    """The AI answer in front of a public support form (plugin support, chat, public).

     **Anonymous** (s1014 L39). The same grounded answer as the dashboard's "Ask for help" (published KB
    + live catalogue), for a visitor with no account, recorded in the admin support stats in the
    platform organization. Returns a `deflection_id` the ticket then carries (`POST /v1/plugin-
    support/tickets`, the chat's ticket form), or that `POST
    /v1/public/support/deflect/{deflectionId}/solved` marks as solved.

    ⛔ Never blocks the ticket: a failed answer comes back with `answer.failure` set (the §2.57 classes)
    and the form keeps its submit button. Spends the presales budget per client and globally before the
    body is read (`429`).

    Args:
        body (PublicSupportDeflectRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PublicSupportAnswer]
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
    body: PublicSupportDeflectRequest,
) -> Error | PublicSupportAnswer | None:
    """The AI answer in front of a public support form (plugin support, chat, public).

     **Anonymous** (s1014 L39). The same grounded answer as the dashboard's "Ask for help" (published KB
    + live catalogue), for a visitor with no account, recorded in the admin support stats in the
    platform organization. Returns a `deflection_id` the ticket then carries (`POST /v1/plugin-
    support/tickets`, the chat's ticket form), or that `POST
    /v1/public/support/deflect/{deflectionId}/solved` marks as solved.

    ⛔ Never blocks the ticket: a failed answer comes back with `answer.failure` set (the §2.57 classes)
    and the form keeps its submit button. Spends the presales budget per client and globally before the
    body is read (`429`).

    Args:
        body (PublicSupportDeflectRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PublicSupportAnswer
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PublicSupportDeflectRequest,
) -> Response[Error | PublicSupportAnswer]:
    """The AI answer in front of a public support form (plugin support, chat, public).

     **Anonymous** (s1014 L39). The same grounded answer as the dashboard's "Ask for help" (published KB
    + live catalogue), for a visitor with no account, recorded in the admin support stats in the
    platform organization. Returns a `deflection_id` the ticket then carries (`POST /v1/plugin-
    support/tickets`, the chat's ticket form), or that `POST
    /v1/public/support/deflect/{deflectionId}/solved` marks as solved.

    ⛔ Never blocks the ticket: a failed answer comes back with `answer.failure` set (the §2.57 classes)
    and the form keeps its submit button. Spends the presales budget per client and globally before the
    body is read (`429`).

    Args:
        body (PublicSupportDeflectRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PublicSupportAnswer]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: PublicSupportDeflectRequest,
) -> Error | PublicSupportAnswer | None:
    """The AI answer in front of a public support form (plugin support, chat, public).

     **Anonymous** (s1014 L39). The same grounded answer as the dashboard's "Ask for help" (published KB
    + live catalogue), for a visitor with no account, recorded in the admin support stats in the
    platform organization. Returns a `deflection_id` the ticket then carries (`POST /v1/plugin-
    support/tickets`, the chat's ticket form), or that `POST
    /v1/public/support/deflect/{deflectionId}/solved` marks as solved.

    ⛔ Never blocks the ticket: a failed answer comes back with `answer.failure` set (the §2.57 classes)
    and the form keeps its submit button. Spends the presales budget per client and globally before the
    body is read (`429`).

    Args:
        body (PublicSupportDeflectRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PublicSupportAnswer
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
