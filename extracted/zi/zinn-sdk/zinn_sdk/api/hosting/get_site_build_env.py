from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_build_env import SiteBuildEnv
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/build-env".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SiteBuildEnv | None:
    if response.status_code == 200:
        response_200 = SiteBuildEnv.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteBuildEnv]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteBuildEnv]:
    """The build variable NAMES a site holds — never their values.

     A build variable is routinely an API key, so there is deliberately no endpoint anywhere in this API
    that reads one back. This returns the names, which is what a customer needs to see what is set and
    replace or remove it. The values live in Vault, per site. Requires `sites.view`.

    A site that has never had variables answers `200` with an empty list — that is not an error. A
    secret store that cannot be READ answers `503`: the two are deliberately distinguishable, because a
    store we cannot reach reported as "no variables" is a build that silently ships without its keys.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteBuildEnv]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteBuildEnv | None:
    """The build variable NAMES a site holds — never their values.

     A build variable is routinely an API key, so there is deliberately no endpoint anywhere in this API
    that reads one back. This returns the names, which is what a customer needs to see what is set and
    replace or remove it. The values live in Vault, per site. Requires `sites.view`.

    A site that has never had variables answers `200` with an empty list — that is not an error. A
    secret store that cannot be READ answers `503`: the two are deliberately distinguishable, because a
    store we cannot reach reported as "no variables" is a build that silently ships without its keys.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteBuildEnv
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteBuildEnv]:
    """The build variable NAMES a site holds — never their values.

     A build variable is routinely an API key, so there is deliberately no endpoint anywhere in this API
    that reads one back. This returns the names, which is what a customer needs to see what is set and
    replace or remove it. The values live in Vault, per site. Requires `sites.view`.

    A site that has never had variables answers `200` with an empty list — that is not an error. A
    secret store that cannot be READ answers `503`: the two are deliberately distinguishable, because a
    store we cannot reach reported as "no variables" is a build that silently ships without its keys.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteBuildEnv]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteBuildEnv | None:
    """The build variable NAMES a site holds — never their values.

     A build variable is routinely an API key, so there is deliberately no endpoint anywhere in this API
    that reads one back. This returns the names, which is what a customer needs to see what is set and
    replace or remove it. The values live in Vault, per site. Requires `sites.view`.

    A site that has never had variables answers `200` with an empty list — that is not an error. A
    secret store that cannot be READ answers `503`: the two are deliberately distinguishable, because a
    store we cannot reach reported as "no variables" is a build that silently ships without its keys.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteBuildEnv
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
