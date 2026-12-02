from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_addon_switches_response_200 import ListAddonSwitchesResponse200
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/addon-switches",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListAddonSwitchesResponse200 | None:
    if response.status_code == 200:
        response_200 = ListAddonSwitchesResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ListAddonSwitchesResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListAddonSwitchesResponse200]:
    """The launch switches of add-ons that ship off (staff).

     Every add-on that ships behind a launch switch (`docs/1081` §2), with its state. While a switch is
    off the add-on is offered only to the organisations in `pilot_org_ids` (the test organisations a
    live proof runs on); the catalogue, the panel and the purchase door all ask the same switch. A
    missing switch reads off. Requires `extras.fulfil` or `billing.entitlement.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAddonSwitchesResponse200]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | ListAddonSwitchesResponse200 | None:
    """The launch switches of add-ons that ship off (staff).

     Every add-on that ships behind a launch switch (`docs/1081` §2), with its state. While a switch is
    off the add-on is offered only to the organisations in `pilot_org_ids` (the test organisations a
    live proof runs on); the catalogue, the panel and the purchase door all ask the same switch. A
    missing switch reads off. Requires `extras.fulfil` or `billing.entitlement.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAddonSwitchesResponse200
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListAddonSwitchesResponse200]:
    """The launch switches of add-ons that ship off (staff).

     Every add-on that ships behind a launch switch (`docs/1081` §2), with its state. While a switch is
    off the add-on is offered only to the organisations in `pilot_org_ids` (the test organisations a
    live proof runs on); the catalogue, the panel and the purchase door all ask the same switch. A
    missing switch reads off. Requires `extras.fulfil` or `billing.entitlement.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAddonSwitchesResponse200]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | ListAddonSwitchesResponse200 | None:
    """The launch switches of add-ons that ship off (staff).

     Every add-on that ships behind a launch switch (`docs/1081` §2), with its state. While a switch is
    off the add-on is offered only to the organisations in `pilot_org_ids` (the test organisations a
    live proof runs on); the catalogue, the panel and the purchase door all ask the same switch. A
    missing switch reads off. Requires `extras.fulfil` or `billing.entitlement.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAddonSwitchesResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
