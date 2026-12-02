from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.waap_domain import WaapDomain
from ...models.waap_mode_request import WaapModeRequest
from ...types import Response


def _get_kwargs(
    domain_id: str,
    *,
    body: WaapModeRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/waap/domains/{domain_id}/mode".format(
            domain_id=quote(str(domain_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | WaapDomain | None:
    if response.status_code == 200:
        response_200 = WaapDomain.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | WaapDomain]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    domain_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: WaapModeRequest,
) -> Response[Error | WaapDomain]:
    """Switch a protected domain between monitor, block and off.

     The one call here that changes whether traffic is refused. Requires `connections.manage`: it writes
    to the customer's connected account, so the read key the list call takes is not enough.

    ⛔ The response reports the mode the provider says is **now in force**, which is not necessarily the
    one that was requested: providers apply some transitions asynchronously and refuse others outright.
    Echoing the request back would leave every screen showing a protection state that was never applied.

    ⛔ `locked` is rejected with `422`: it is a state the provider assigns, never one that can be
    requested, and accepting it would build a control that always fails.

    Args:
        domain_id (str):
        body (WaapModeRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | WaapDomain]
    """

    kwargs = _get_kwargs(
        domain_id=domain_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    domain_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: WaapModeRequest,
) -> Error | WaapDomain | None:
    """Switch a protected domain between monitor, block and off.

     The one call here that changes whether traffic is refused. Requires `connections.manage`: it writes
    to the customer's connected account, so the read key the list call takes is not enough.

    ⛔ The response reports the mode the provider says is **now in force**, which is not necessarily the
    one that was requested: providers apply some transitions asynchronously and refuse others outright.
    Echoing the request back would leave every screen showing a protection state that was never applied.

    ⛔ `locked` is rejected with `422`: it is a state the provider assigns, never one that can be
    requested, and accepting it would build a control that always fails.

    Args:
        domain_id (str):
        body (WaapModeRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | WaapDomain
    """

    return sync_detailed(
        domain_id=domain_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    domain_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: WaapModeRequest,
) -> Response[Error | WaapDomain]:
    """Switch a protected domain between monitor, block and off.

     The one call here that changes whether traffic is refused. Requires `connections.manage`: it writes
    to the customer's connected account, so the read key the list call takes is not enough.

    ⛔ The response reports the mode the provider says is **now in force**, which is not necessarily the
    one that was requested: providers apply some transitions asynchronously and refuse others outright.
    Echoing the request back would leave every screen showing a protection state that was never applied.

    ⛔ `locked` is rejected with `422`: it is a state the provider assigns, never one that can be
    requested, and accepting it would build a control that always fails.

    Args:
        domain_id (str):
        body (WaapModeRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | WaapDomain]
    """

    kwargs = _get_kwargs(
        domain_id=domain_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    domain_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: WaapModeRequest,
) -> Error | WaapDomain | None:
    """Switch a protected domain between monitor, block and off.

     The one call here that changes whether traffic is refused. Requires `connections.manage`: it writes
    to the customer's connected account, so the read key the list call takes is not enough.

    ⛔ The response reports the mode the provider says is **now in force**, which is not necessarily the
    one that was requested: providers apply some transitions asynchronously and refuse others outright.
    Echoing the request back would leave every screen showing a protection state that was never applied.

    ⛔ `locked` is rejected with `422`: it is a state the provider assigns, never one that can be
    requested, and accepting it would build a control that always fails.

    Args:
        domain_id (str):
        body (WaapModeRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | WaapDomain
    """

    return (
        await asyncio_detailed(
            domain_id=domain_id,
            client=client,
            body=body,
        )
    ).parsed
