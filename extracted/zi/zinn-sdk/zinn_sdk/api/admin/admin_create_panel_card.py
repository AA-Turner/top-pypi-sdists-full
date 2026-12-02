from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_panel_card import AdminPanelCard
from ...models.admin_panel_card_input import AdminPanelCardInput
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: AdminPanelCardInput,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/panel-cards",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AdminPanelCard | Error | None:
    if response.status_code == 201:
        response_201 = AdminPanelCard.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AdminPanelCard | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AdminPanelCardInput,
) -> Response[AdminPanelCard | Error]:
    """Add a card to every hosted site's dashboard (staff).

     Requires staff `wpplugins.publish`. The card reaches every hosted site it applies to within the
    panel's cache TTL, and its copy enters the translation pipeline in this same request, so the other
    57 languages start immediately.

    Args:
        body (AdminPanelCardInput): Fields to create or update a card. Everything is optional on a
            `PATCH`; `slug` is accepted only on create.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminPanelCard | Error]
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
    body: AdminPanelCardInput,
) -> AdminPanelCard | Error | None:
    """Add a card to every hosted site's dashboard (staff).

     Requires staff `wpplugins.publish`. The card reaches every hosted site it applies to within the
    panel's cache TTL, and its copy enters the translation pipeline in this same request, so the other
    57 languages start immediately.

    Args:
        body (AdminPanelCardInput): Fields to create or update a card. Everything is optional on a
            `PATCH`; `slug` is accepted only on create.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminPanelCard | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AdminPanelCardInput,
) -> Response[AdminPanelCard | Error]:
    """Add a card to every hosted site's dashboard (staff).

     Requires staff `wpplugins.publish`. The card reaches every hosted site it applies to within the
    panel's cache TTL, and its copy enters the translation pipeline in this same request, so the other
    57 languages start immediately.

    Args:
        body (AdminPanelCardInput): Fields to create or update a card. Everything is optional on a
            `PATCH`; `slug` is accepted only on create.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminPanelCard | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: AdminPanelCardInput,
) -> AdminPanelCard | Error | None:
    """Add a card to every hosted site's dashboard (staff).

     Requires staff `wpplugins.publish`. The card reaches every hosted site it applies to within the
    panel's cache TTL, and its copy enters the translation pipeline in this same request, so the other
    57 languages start immediately.

    Args:
        body (AdminPanelCardInput): Fields to create or update a card. Everything is optional on a
            `PATCH`; `slug` is accepted only on create.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminPanelCard | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
