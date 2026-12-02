from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_panel_licences_response_200 import ListPanelLicencesResponse200
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/panels/licences",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListPanelLicencesResponse200 | None:
    if response.status_code == 200:
        response_200 = ListPanelLicencesResponse200.from_dict(response.json())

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
) -> Response[Error | ListPanelLicencesResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListPanelLicencesResponse200]:
    """The control-panel licences this organisation holds.

     Every licence except released ones. ⛔ A `suspended` licence is still listed: the charge has stopped
    but the record has not, and it comes back automatically when the account returns to good standing.
    Requires `sites.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListPanelLicencesResponse200]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | ListPanelLicencesResponse200 | None:
    """The control-panel licences this organisation holds.

     Every licence except released ones. ⛔ A `suspended` licence is still listed: the charge has stopped
    but the record has not, and it comes back automatically when the account returns to good standing.
    Requires `sites.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListPanelLicencesResponse200
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListPanelLicencesResponse200]:
    """The control-panel licences this organisation holds.

     Every licence except released ones. ⛔ A `suspended` licence is still listed: the charge has stopped
    but the record has not, and it comes back automatically when the account returns to good standing.
    Requires `sites.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListPanelLicencesResponse200]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | ListPanelLicencesResponse200 | None:
    """The control-panel licences this organisation holds.

     Every licence except released ones. ⛔ A `suspended` licence is still listed: the charge has stopped
    but the record has not, and it comes back automatically when the account returns to good standing.
    Requires `sites.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListPanelLicencesResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
