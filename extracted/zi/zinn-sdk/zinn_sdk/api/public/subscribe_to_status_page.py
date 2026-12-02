from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.status_subscribe_request import StatusSubscribeRequest
from ...models.status_subscribe_result import StatusSubscribeResult
from ...types import Response


def _get_kwargs(
    *,
    body: StatusSubscribeRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/public/status/subscribe",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | StatusSubscribeResult | None:
    if response.status_code == 202:
        response_202 = StatusSubscribeResult.from_dict(response.json())

        return response_202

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
) -> Response[Error | StatusSubscribeResult]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: StatusSubscribeRequest,
) -> Response[Error | StatusSubscribeResult]:
    """Ask for email updates from the public status page.

     docs/121. Unauthenticated — a prospect subscribing has no account.

    ⛔ **Double opt-in.** The address receives exactly one thing until it confirms: its own confirmation
    link. Anyone can type anyone's address into a public form, and single opt-in would make this
    endpoint a way to mail strangers from our domain.

    ⛔ The response is identical whether or not the address is already known. Confirming that a given
    address is on the list would be an enumeration oracle, and this list contains prospects and
    journalists. Rate limited per client.

    Args:
        body (StatusSubscribeRequest): Ask for status updates by e-mail OR by webhook. ⛔ Exactly
            one of `email` and `endpoint` is accepted, decided by `kind`: sending the wrong one, or
            both, is a `422` rather than a silently ignored half — somebody subscribing an address,
            seeing a 202 and waiting for mail that was never going to come is the failure that refusal
            prevents.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StatusSubscribeResult]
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
    body: StatusSubscribeRequest,
) -> Error | StatusSubscribeResult | None:
    """Ask for email updates from the public status page.

     docs/121. Unauthenticated — a prospect subscribing has no account.

    ⛔ **Double opt-in.** The address receives exactly one thing until it confirms: its own confirmation
    link. Anyone can type anyone's address into a public form, and single opt-in would make this
    endpoint a way to mail strangers from our domain.

    ⛔ The response is identical whether or not the address is already known. Confirming that a given
    address is on the list would be an enumeration oracle, and this list contains prospects and
    journalists. Rate limited per client.

    Args:
        body (StatusSubscribeRequest): Ask for status updates by e-mail OR by webhook. ⛔ Exactly
            one of `email` and `endpoint` is accepted, decided by `kind`: sending the wrong one, or
            both, is a `422` rather than a silently ignored half — somebody subscribing an address,
            seeing a 202 and waiting for mail that was never going to come is the failure that refusal
            prevents.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StatusSubscribeResult
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: StatusSubscribeRequest,
) -> Response[Error | StatusSubscribeResult]:
    """Ask for email updates from the public status page.

     docs/121. Unauthenticated — a prospect subscribing has no account.

    ⛔ **Double opt-in.** The address receives exactly one thing until it confirms: its own confirmation
    link. Anyone can type anyone's address into a public form, and single opt-in would make this
    endpoint a way to mail strangers from our domain.

    ⛔ The response is identical whether or not the address is already known. Confirming that a given
    address is on the list would be an enumeration oracle, and this list contains prospects and
    journalists. Rate limited per client.

    Args:
        body (StatusSubscribeRequest): Ask for status updates by e-mail OR by webhook. ⛔ Exactly
            one of `email` and `endpoint` is accepted, decided by `kind`: sending the wrong one, or
            both, is a `422` rather than a silently ignored half — somebody subscribing an address,
            seeing a 202 and waiting for mail that was never going to come is the failure that refusal
            prevents.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StatusSubscribeResult]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: StatusSubscribeRequest,
) -> Error | StatusSubscribeResult | None:
    """Ask for email updates from the public status page.

     docs/121. Unauthenticated — a prospect subscribing has no account.

    ⛔ **Double opt-in.** The address receives exactly one thing until it confirms: its own confirmation
    link. Anyone can type anyone's address into a public form, and single opt-in would make this
    endpoint a way to mail strangers from our domain.

    ⛔ The response is identical whether or not the address is already known. Confirming that a given
    address is on the list would be an enumeration oracle, and this list contains prospects and
    journalists. Rate limited per client.

    Args:
        body (StatusSubscribeRequest): Ask for status updates by e-mail OR by webhook. ⛔ Exactly
            one of `email` and `endpoint` is accepted, decided by `kind`: sending the wrong one, or
            both, is a `422` rather than a silently ignored half — somebody subscribing an address,
            seeing a 202 and waiting for mail that was never going to come is the failure that refusal
            prevents.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StatusSubscribeResult
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
