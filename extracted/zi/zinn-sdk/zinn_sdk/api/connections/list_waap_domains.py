from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.waap_domain_list import WaapDomainList
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/waap/domains",
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | WaapDomainList | None:
    if response.status_code == 200:
        response_200 = WaapDomainList.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | WaapDomainList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | WaapDomainList]:
    """Domains protected by the organisation's WAAP account, and what the policy did.

     Web application and API protection on the customer's own account.

    ⛔⛔ **`mode` is mandatory reading and no client may render a domain as "protected" without it.**
    `monitor` evaluates every rule, logs every match and **delivers the traffic anyway** — it produces
    analytics, shows threats detected, and blocks nothing. On a dashboard it is indistinguishable from
    `block` unless the mode is shown.

    `locked` is a fourth state the **provider** assigns (usually for billing) and the customer cannot
    change; it is not a mode they chose and a toggle will not clear it.

    ⛔ `total_requests` and `blocked_requests` are `null` when the provider does not report them — never
    `0`. "Nothing was blocked" and "we cannot see what was blocked" are opposite answers.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | WaapDomainList]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | WaapDomainList | None:
    """Domains protected by the organisation's WAAP account, and what the policy did.

     Web application and API protection on the customer's own account.

    ⛔⛔ **`mode` is mandatory reading and no client may render a domain as "protected" without it.**
    `monitor` evaluates every rule, logs every match and **delivers the traffic anyway** — it produces
    analytics, shows threats detected, and blocks nothing. On a dashboard it is indistinguishable from
    `block` unless the mode is shown.

    `locked` is a fourth state the **provider** assigns (usually for billing) and the customer cannot
    change; it is not a mode they chose and a toggle will not clear it.

    ⛔ `total_requests` and `blocked_requests` are `null` when the provider does not report them — never
    `0`. "Nothing was blocked" and "we cannot see what was blocked" are opposite answers.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | WaapDomainList
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | WaapDomainList]:
    """Domains protected by the organisation's WAAP account, and what the policy did.

     Web application and API protection on the customer's own account.

    ⛔⛔ **`mode` is mandatory reading and no client may render a domain as "protected" without it.**
    `monitor` evaluates every rule, logs every match and **delivers the traffic anyway** — it produces
    analytics, shows threats detected, and blocks nothing. On a dashboard it is indistinguishable from
    `block` unless the mode is shown.

    `locked` is a fourth state the **provider** assigns (usually for billing) and the customer cannot
    change; it is not a mode they chose and a toggle will not clear it.

    ⛔ `total_requests` and `blocked_requests` are `null` when the provider does not report them — never
    `0`. "Nothing was blocked" and "we cannot see what was blocked" are opposite answers.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | WaapDomainList]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | WaapDomainList | None:
    """Domains protected by the organisation's WAAP account, and what the policy did.

     Web application and API protection on the customer's own account.

    ⛔⛔ **`mode` is mandatory reading and no client may render a domain as "protected" without it.**
    `monitor` evaluates every rule, logs every match and **delivers the traffic anyway** — it produces
    analytics, shows threats detected, and blocks nothing. On a dashboard it is indistinguishable from
    `block` unless the mode is shown.

    `locked` is a fourth state the **provider** assigns (usually for billing) and the customer cannot
    change; it is not a mode they chose and a toggle will not clear it.

    ⛔ `total_requests` and `blocked_requests` are `null` when the provider does not report them — never
    `0`. "Nothing was blocked" and "we cannot see what was blocked" are opposite answers.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | WaapDomainList
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
