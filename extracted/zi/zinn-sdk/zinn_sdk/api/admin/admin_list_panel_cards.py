from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_panel_card_list import AdminPanelCardList
from ...models.error import Error
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/panel-cards",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminPanelCardList | Error | None:
    if response.status_code == 200:
        response_200 = AdminPanelCardList.from_dict(response.json())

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
) -> Response[AdminPanelCardList | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdminPanelCardList | Error]:
    """The cards every hosted site's dashboard shows (staff).

     Requires staff `wpplugins.publish`.

    Returns every card, the choice lists the editor needs, and the **rollout** figures — which are
    counted from sites that asked us for their panel, never from what we published. A release row and a
    converge that exited `0` are claims about our own intent; a fetch is evidence a real WordPress is
    running the plugin.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminPanelCardList | Error]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> AdminPanelCardList | Error | None:
    """The cards every hosted site's dashboard shows (staff).

     Requires staff `wpplugins.publish`.

    Returns every card, the choice lists the editor needs, and the **rollout** figures — which are
    counted from sites that asked us for their panel, never from what we published. A release row and a
    converge that exited `0` are claims about our own intent; a fetch is evidence a real WordPress is
    running the plugin.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminPanelCardList | Error
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdminPanelCardList | Error]:
    """The cards every hosted site's dashboard shows (staff).

     Requires staff `wpplugins.publish`.

    Returns every card, the choice lists the editor needs, and the **rollout** figures — which are
    counted from sites that asked us for their panel, never from what we published. A release row and a
    converge that exited `0` are claims about our own intent; a fetch is evidence a real WordPress is
    running the plugin.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminPanelCardList | Error]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> AdminPanelCardList | Error | None:
    """The cards every hosted site's dashboard shows (staff).

     Requires staff `wpplugins.publish`.

    Returns every card, the choice lists the editor needs, and the **rollout** figures — which are
    counted from sites that asked us for their panel, never from what we published. A release row and a
    converge that exited `0` are claims about our own intent; a fetch is evidence a real WordPress is
    running the plugin.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminPanelCardList | Error
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
