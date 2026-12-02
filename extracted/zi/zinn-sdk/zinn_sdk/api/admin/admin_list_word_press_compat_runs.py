from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_word_press_compat_run_list import AdminWordPressCompatRunList
from ...models.error import Error
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/wordpress/compat-runs",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminWordPressCompatRunList | Error | None:
    if response.status_code == 200:
        response_200 = AdminWordPressCompatRunList.from_dict(response.json())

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
) -> Response[AdminWordPressCompatRunList | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdminWordPressCompatRunList | Error]:
    """Which WordPress releases our plugins pass on (staff).

     Requires staff `wpplugins.publish`. One row per release wordpress.org offers — the current stable
    and the security release of each supported branch — with the result of installing, activating and
    exercising every Zinn® plugin on a real WordPress of that release. Filled by the `zinn-wordpress-
    compat-watch` schedule every 30 minutes; a failure raises `ZinnWordPressPluginIncompatible` to the
    owner. `armed: false` means this deployment holds no CI credential, so nothing is being tested.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminWordPressCompatRunList | Error]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> AdminWordPressCompatRunList | Error | None:
    """Which WordPress releases our plugins pass on (staff).

     Requires staff `wpplugins.publish`. One row per release wordpress.org offers — the current stable
    and the security release of each supported branch — with the result of installing, activating and
    exercising every Zinn® plugin on a real WordPress of that release. Filled by the `zinn-wordpress-
    compat-watch` schedule every 30 minutes; a failure raises `ZinnWordPressPluginIncompatible` to the
    owner. `armed: false` means this deployment holds no CI credential, so nothing is being tested.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminWordPressCompatRunList | Error
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdminWordPressCompatRunList | Error]:
    """Which WordPress releases our plugins pass on (staff).

     Requires staff `wpplugins.publish`. One row per release wordpress.org offers — the current stable
    and the security release of each supported branch — with the result of installing, activating and
    exercising every Zinn® plugin on a real WordPress of that release. Filled by the `zinn-wordpress-
    compat-watch` schedule every 30 minutes; a failure raises `ZinnWordPressPluginIncompatible` to the
    owner. `armed: false` means this deployment holds no CI credential, so nothing is being tested.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminWordPressCompatRunList | Error]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> AdminWordPressCompatRunList | Error | None:
    """Which WordPress releases our plugins pass on (staff).

     Requires staff `wpplugins.publish`. One row per release wordpress.org offers — the current stable
    and the security release of each supported branch — with the result of installing, activating and
    exercising every Zinn® plugin on a real WordPress of that release. Filled by the `zinn-wordpress-
    compat-watch` schedule every 30 minutes; a failure raises `ZinnWordPressPluginIncompatible` to the
    owner. `armed: false` means this deployment holds no CI credential, so nothing is being tested.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminWordPressCompatRunList | Error
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
