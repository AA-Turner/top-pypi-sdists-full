from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.agents_settings import AgentsSettings
from ...models.agents_settings_update import AgentsSettingsUpdate
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: AgentsSettingsUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/admin/agents/settings",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AgentsSettings | Error | None:
    if response.status_code == 200:
        response_200 = AgentsSettings.from_dict(response.json())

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
) -> Response[AgentsSettings | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AgentsSettingsUpdate,
) -> Response[AgentsSettings | Error]:
    """Switch Zinn® Agents on or off, or change the pilot list (staff, audit-logged).

     Requires staff + `fleet.manage`. While `enabled` is false only the pilot organisations may deploy;
    turning it on opens the product to every customer whose plan allows it.

    Args:
        body (AgentsSettingsUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgentsSettings | Error]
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
    body: AgentsSettingsUpdate,
) -> AgentsSettings | Error | None:
    """Switch Zinn® Agents on or off, or change the pilot list (staff, audit-logged).

     Requires staff + `fleet.manage`. While `enabled` is false only the pilot organisations may deploy;
    turning it on opens the product to every customer whose plan allows it.

    Args:
        body (AgentsSettingsUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgentsSettings | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AgentsSettingsUpdate,
) -> Response[AgentsSettings | Error]:
    """Switch Zinn® Agents on or off, or change the pilot list (staff, audit-logged).

     Requires staff + `fleet.manage`. While `enabled` is false only the pilot organisations may deploy;
    turning it on opens the product to every customer whose plan allows it.

    Args:
        body (AgentsSettingsUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgentsSettings | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: AgentsSettingsUpdate,
) -> AgentsSettings | Error | None:
    """Switch Zinn® Agents on or off, or change the pilot list (staff, audit-logged).

     Requires staff + `fleet.manage`. While `enabled` is false only the pilot organisations may deploy;
    turning it on opens the product to every customer whose plan allows it.

    Args:
        body (AgentsSettingsUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgentsSettings | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
