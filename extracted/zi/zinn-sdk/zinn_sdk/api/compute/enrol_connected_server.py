from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.connect_refusal import ConnectRefusal
from ...models.enrol_connected_server_body import EnrolConnectedServerBody
from ...models.enrol_connected_server_response_200 import EnrolConnectedServerResponse200
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: EnrolConnectedServerBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/connect/enrol",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ConnectRefusal | EnrolConnectedServerResponse200 | Error | None:
    if response.status_code == 200:
        response_200 = EnrolConnectedServerResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = ConnectRefusal.from_dict(response.json())

        return response_400

    if response.status_code == 401:
        response_401 = ConnectRefusal.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = ConnectRefusal.from_dict(response.json())

        return response_403

    if response.status_code == 409:
        response_409 = ConnectRefusal.from_dict(response.json())

        return response_409

    if response.status_code == 410:
        response_410 = ConnectRefusal.from_dict(response.json())

        return response_410

    if response.status_code == 422:
        response_422 = ConnectRefusal.from_dict(response.json())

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
) -> Response[ConnectRefusal | EnrolConnectedServerResponse200 | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: EnrolConnectedServerBody,
) -> Response[ConnectRefusal | EnrolConnectedServerResponse200 | Error]:
    """Redeem a single-use install token (machine-to-engine).

     Called once by the install script. Checks the token (single use, 30 minutes) and the operating
    system (AlmaLinux 9/10, Rocky 9/10, Ubuntu 24.04/26.04); returns the agent token once (stored as a
    digest only). Refusal codes: `unknown_token` 401, `token_used` 409, `token_expired` 410, `wrong_org`
    403, `unsupported_os` / `os_mismatch` 422. Throttled `connect-agent` 60/min.

    Args:
        body (EnrolConnectedServerBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ConnectRefusal | EnrolConnectedServerResponse200 | Error]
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
    body: EnrolConnectedServerBody,
) -> ConnectRefusal | EnrolConnectedServerResponse200 | Error | None:
    """Redeem a single-use install token (machine-to-engine).

     Called once by the install script. Checks the token (single use, 30 minutes) and the operating
    system (AlmaLinux 9/10, Rocky 9/10, Ubuntu 24.04/26.04); returns the agent token once (stored as a
    digest only). Refusal codes: `unknown_token` 401, `token_used` 409, `token_expired` 410, `wrong_org`
    403, `unsupported_os` / `os_mismatch` 422. Throttled `connect-agent` 60/min.

    Args:
        body (EnrolConnectedServerBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ConnectRefusal | EnrolConnectedServerResponse200 | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: EnrolConnectedServerBody,
) -> Response[ConnectRefusal | EnrolConnectedServerResponse200 | Error]:
    """Redeem a single-use install token (machine-to-engine).

     Called once by the install script. Checks the token (single use, 30 minutes) and the operating
    system (AlmaLinux 9/10, Rocky 9/10, Ubuntu 24.04/26.04); returns the agent token once (stored as a
    digest only). Refusal codes: `unknown_token` 401, `token_used` 409, `token_expired` 410, `wrong_org`
    403, `unsupported_os` / `os_mismatch` 422. Throttled `connect-agent` 60/min.

    Args:
        body (EnrolConnectedServerBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ConnectRefusal | EnrolConnectedServerResponse200 | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: EnrolConnectedServerBody,
) -> ConnectRefusal | EnrolConnectedServerResponse200 | Error | None:
    """Redeem a single-use install token (machine-to-engine).

     Called once by the install script. Checks the token (single use, 30 minutes) and the operating
    system (AlmaLinux 9/10, Rocky 9/10, Ubuntu 24.04/26.04); returns the agent token once (stored as a
    digest only). Refusal codes: `unknown_token` 401, `token_used` 409, `token_expired` 410, `wrong_org`
    403, `unsupported_os` / `os_mismatch` 422. Throttled `connect-agent` 60/min.

    Args:
        body (EnrolConnectedServerBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ConnectRefusal | EnrolConnectedServerResponse200 | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
