from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.remove_seo_data_key_source import RemoveSeoDataKeySource
from ...types import Response


def _get_kwargs(
    source: RemoveSeoDataKeySource,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/v1/seo-connection/data-sources/{source}/key".format(
            source=quote(str(source), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Any | Error | None:
    if response.status_code == 204:
        response_204 = cast(Any, None)
        return response_204

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Any | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    source: RemoveSeoDataKeySource,
    *,
    client: AuthenticatedClient,
) -> Response[Any | Error]:
    """Forget the organization's key for one source (deleted from Vault).

     Deletes the key from Vault and pauses every feed that used it (`paused_key`); the history stays.
    Removing a key that is not there is not an error. Needs `seo.run`.

    Args:
        source (RemoveSeoDataKeySource):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
    """

    kwargs = _get_kwargs(
        source=source,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    source: RemoveSeoDataKeySource,
    *,
    client: AuthenticatedClient,
) -> Any | Error | None:
    """Forget the organization's key for one source (deleted from Vault).

     Deletes the key from Vault and pauses every feed that used it (`paused_key`); the history stays.
    Removing a key that is not there is not an error. Needs `seo.run`.

    Args:
        source (RemoveSeoDataKeySource):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return sync_detailed(
        source=source,
        client=client,
    ).parsed


async def asyncio_detailed(
    source: RemoveSeoDataKeySource,
    *,
    client: AuthenticatedClient,
) -> Response[Any | Error]:
    """Forget the organization's key for one source (deleted from Vault).

     Deletes the key from Vault and pauses every feed that used it (`paused_key`); the history stays.
    Removing a key that is not there is not an error. Needs `seo.run`.

    Args:
        source (RemoveSeoDataKeySource):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
    """

    kwargs = _get_kwargs(
        source=source,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    source: RemoveSeoDataKeySource,
    *,
    client: AuthenticatedClient,
) -> Any | Error | None:
    """Forget the organization's key for one source (deleted from Vault).

     Deletes the key from Vault and pauses every feed that used it (`paused_key`); the history stays.
    Removing a key that is not there is not an error. Needs `seo.run`.

    Args:
        source (RemoveSeoDataKeySource):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return (
        await asyncio_detailed(
            source=source,
            client=client,
        )
    ).parsed
