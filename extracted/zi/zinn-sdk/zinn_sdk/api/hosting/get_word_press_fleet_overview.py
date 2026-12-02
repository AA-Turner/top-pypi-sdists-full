from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.word_press_fleet_overview import WordPressFleetOverview
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/wordpress/overview",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | WordPressFleetOverview | None:
    if response.status_code == 200:
        response_200 = WordPressFleetOverview.from_dict(response.json())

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
) -> Response[Error | WordPressFleetOverview]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | WordPressFleetOverview]:
    """Count the caller's whole WordPress estate by posture.

     The manager's tiles, counted over **every** site in scope rather than over the current page. ⛔ A
    tile derived from one page would read *"3 sites need attention"* and mean *"3 on this page"*, which
    is the reading a customer will not make.

    `never_collected` is reported separately from `unknown` on purpose: the first is *"nobody has ever
    asked this site"*, the second also covers *"we asked and the platform declined to say"*. Requires
    `sites.view`.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | WordPressFleetOverview]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Error | WordPressFleetOverview | None:
    """Count the caller's whole WordPress estate by posture.

     The manager's tiles, counted over **every** site in scope rather than over the current page. ⛔ A
    tile derived from one page would read *"3 sites need attention"* and mean *"3 on this page"*, which
    is the reading a customer will not make.

    `never_collected` is reported separately from `unknown` on purpose: the first is *"nobody has ever
    asked this site"*, the second also covers *"we asked and the platform declined to say"*. Requires
    `sites.view`.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | WordPressFleetOverview
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | WordPressFleetOverview]:
    """Count the caller's whole WordPress estate by posture.

     The manager's tiles, counted over **every** site in scope rather than over the current page. ⛔ A
    tile derived from one page would read *"3 sites need attention"* and mean *"3 on this page"*, which
    is the reading a customer will not make.

    `never_collected` is reported separately from `unknown` on purpose: the first is *"nobody has ever
    asked this site"*, the second also covers *"we asked and the platform declined to say"*. Requires
    `sites.view`.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | WordPressFleetOverview]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Error | WordPressFleetOverview | None:
    """Count the caller's whole WordPress estate by posture.

     The manager's tiles, counted over **every** site in scope rather than over the current page. ⛔ A
    tile derived from one page would read *"3 sites need attention"* and mean *"3 on this page"*, which
    is the reading a customer will not make.

    `never_collected` is reported separately from `unknown` on purpose: the first is *"nobody has ever
    asked this site"*, the second also covers *"we asked and the platform declined to say"*. Requires
    `sites.view`.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | WordPressFleetOverview
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
        )
    ).parsed
