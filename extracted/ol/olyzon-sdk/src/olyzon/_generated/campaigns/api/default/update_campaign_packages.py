from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.campaign_packages import CampaignPackages
from ...models.forbidden import Forbidden
from ...models.invalid_request import InvalidRequest
from ...models.not_found import NotFound
from ...models.package_changes import PackageChanges
from ...models.sandbox_unavailable import SandboxUnavailable
from ...models.server_error import ServerError
from ...models.unauthorized import Unauthorized
from ...types import UNSET, Response


def _get_kwargs(
    id: str,
    *,
    body: PackageChanges,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/campaigns/{id}/packages".format(
            id=quote(str(id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> (
    CampaignPackages
    | Forbidden
    | InvalidRequest
    | NotFound
    | SandboxUnavailable
    | ServerError
    | Unauthorized
    | None
):
    if response.status_code == 200:
        response_200 = CampaignPackages.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = InvalidRequest.from_dict(response.json())

        return response_400

    if response.status_code == 401:
        response_401 = Unauthorized.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Forbidden.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = NotFound.from_dict(response.json())

        return response_404

    if response.status_code == 500:
        response_500 = ServerError.from_dict(response.json())

        return response_500

    if response.status_code == 502:
        response_502 = SandboxUnavailable.from_dict(response.json())

        return response_502

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[
    CampaignPackages
    | Forbidden
    | InvalidRequest
    | NotFound
    | SandboxUnavailable
    | ServerError
    | Unauthorized
]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    id: str,
    *,
    client: AuthenticatedClient | Client,
    body: PackageChanges,
) -> Response[
    CampaignPackages
    | Forbidden
    | InvalidRequest
    | NotFound
    | SandboxUnavailable
    | ServerError
    | Unauthorized
]:
    """Installs, updates or removes a campaign's Pulumi providers, synchronously,
    in its org's sandbox: their npm packages, linked as its folder's
    `node_modules`, their plugins, and the `dependencies` of its
    `package.json`. All the changes or none. The only way to install a
    package. A preview made before no longer deploys: its deploy fails.

    Args:
        id (str): A campaign's ID, as metagraph makes it: `cmp_` and a UUIDv7.
        body (PackageChanges): Changes to a campaign's Pulumi providers, by package name
            (`@olyzon-tv/pulumi-…` only): the version to install, `latest` for the
            newest, or `null` to remove it. Those not named keep their version.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CampaignPackages | Forbidden | InvalidRequest | NotFound | SandboxUnavailable | ServerError | Unauthorized]
    """

    kwargs = _get_kwargs(
        id=id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    id: str,
    *,
    client: AuthenticatedClient | Client,
    body: PackageChanges,
) -> (
    CampaignPackages
    | Forbidden
    | InvalidRequest
    | NotFound
    | SandboxUnavailable
    | ServerError
    | Unauthorized
    | None
):
    """Installs, updates or removes a campaign's Pulumi providers, synchronously,
    in its org's sandbox: their npm packages, linked as its folder's
    `node_modules`, their plugins, and the `dependencies` of its
    `package.json`. All the changes or none. The only way to install a
    package. A preview made before no longer deploys: its deploy fails.

    Args:
        id (str): A campaign's ID, as metagraph makes it: `cmp_` and a UUIDv7.
        body (PackageChanges): Changes to a campaign's Pulumi providers, by package name
            (`@olyzon-tv/pulumi-…` only): the version to install, `latest` for the
            newest, or `null` to remove it. Those not named keep their version.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CampaignPackages | Forbidden | InvalidRequest | NotFound | SandboxUnavailable | ServerError | Unauthorized
    """

    return sync_detailed(
        id=id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    id: str,
    *,
    client: AuthenticatedClient | Client,
    body: PackageChanges,
) -> Response[
    CampaignPackages
    | Forbidden
    | InvalidRequest
    | NotFound
    | SandboxUnavailable
    | ServerError
    | Unauthorized
]:
    """Installs, updates or removes a campaign's Pulumi providers, synchronously,
    in its org's sandbox: their npm packages, linked as its folder's
    `node_modules`, their plugins, and the `dependencies` of its
    `package.json`. All the changes or none. The only way to install a
    package. A preview made before no longer deploys: its deploy fails.

    Args:
        id (str): A campaign's ID, as metagraph makes it: `cmp_` and a UUIDv7.
        body (PackageChanges): Changes to a campaign's Pulumi providers, by package name
            (`@olyzon-tv/pulumi-…` only): the version to install, `latest` for the
            newest, or `null` to remove it. Those not named keep their version.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CampaignPackages | Forbidden | InvalidRequest | NotFound | SandboxUnavailable | ServerError | Unauthorized]
    """

    kwargs = _get_kwargs(
        id=id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    id: str,
    *,
    client: AuthenticatedClient | Client,
    body: PackageChanges,
) -> (
    CampaignPackages
    | Forbidden
    | InvalidRequest
    | NotFound
    | SandboxUnavailable
    | ServerError
    | Unauthorized
    | None
):
    """Installs, updates or removes a campaign's Pulumi providers, synchronously,
    in its org's sandbox: their npm packages, linked as its folder's
    `node_modules`, their plugins, and the `dependencies` of its
    `package.json`. All the changes or none. The only way to install a
    package. A preview made before no longer deploys: its deploy fails.

    Args:
        id (str): A campaign's ID, as metagraph makes it: `cmp_` and a UUIDv7.
        body (PackageChanges): Changes to a campaign's Pulumi providers, by package name
            (`@olyzon-tv/pulumi-…` only): the version to install, `latest` for the
            newest, or `null` to remove it. Those not named keep their version.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CampaignPackages | Forbidden | InvalidRequest | NotFound | SandboxUnavailable | ServerError | Unauthorized
    """

    return (
        await asyncio_detailed(
            id=id,
            client=client,
            body=body,
        )
    ).parsed
