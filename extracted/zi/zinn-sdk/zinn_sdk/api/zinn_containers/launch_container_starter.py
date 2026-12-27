from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.container_starter_launch import ContainerStarterLaunch
from ...models.container_starter_result import ContainerStarterResult
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: ContainerStarterLaunch,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/containers/starters/launch",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ContainerStarterResult | Error | None:
    if response.status_code == 201:
        response_201 = ContainerStarterResult.from_dict(response.json())

        return response_201

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())

        return response_400

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 402:
        response_402 = Error.from_dict(response.json())

        return response_402

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if response.status_code == 502:
        response_502 = Error.from_dict(response.json())

        return response_502

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ContainerStarterResult | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ContainerStarterLaunch,
    org_id: UUID | Unset = UNSET,
) -> Response[ContainerStarterResult | Error]:
    """Build and deploy the website described by a starter's content.

     Gated on `hosting.deploy.manage`. Creates the app on `plan` with a volume (what visitors send is
    kept there), stamped `source` = `starter_<kind>`, and starts a build that deploys itself. The page
    where the owner reads what visitors sent is `entries_path`, protected by `entries_password`: that
    password is in this answer only, and is kept as the app's `ADMIN_PASSWORD` secret. No AI call.
    Audited as `container.starter` (never the password).

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ContainerStarterLaunch):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContainerStarterResult | Error]
    """

    kwargs = _get_kwargs(
        body=body,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: ContainerStarterLaunch,
    org_id: UUID | Unset = UNSET,
) -> ContainerStarterResult | Error | None:
    """Build and deploy the website described by a starter's content.

     Gated on `hosting.deploy.manage`. Creates the app on `plan` with a volume (what visitors send is
    kept there), stamped `source` = `starter_<kind>`, and starts a build that deploys itself. The page
    where the owner reads what visitors sent is `entries_path`, protected by `entries_password`: that
    password is in this answer only, and is kept as the app's `ADMIN_PASSWORD` secret. No AI call.
    Audited as `container.starter` (never the password).

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ContainerStarterLaunch):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContainerStarterResult | Error
    """

    return sync_detailed(
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ContainerStarterLaunch,
    org_id: UUID | Unset = UNSET,
) -> Response[ContainerStarterResult | Error]:
    """Build and deploy the website described by a starter's content.

     Gated on `hosting.deploy.manage`. Creates the app on `plan` with a volume (what visitors send is
    kept there), stamped `source` = `starter_<kind>`, and starts a build that deploys itself. The page
    where the owner reads what visitors sent is `entries_path`, protected by `entries_password`: that
    password is in this answer only, and is kept as the app's `ADMIN_PASSWORD` secret. No AI call.
    Audited as `container.starter` (never the password).

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ContainerStarterLaunch):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContainerStarterResult | Error]
    """

    kwargs = _get_kwargs(
        body=body,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: ContainerStarterLaunch,
    org_id: UUID | Unset = UNSET,
) -> ContainerStarterResult | Error | None:
    """Build and deploy the website described by a starter's content.

     Gated on `hosting.deploy.manage`. Creates the app on `plan` with a volume (what visitors send is
    kept there), stamped `source` = `starter_<kind>`, and starts a build that deploys itself. The page
    where the owner reads what visitors sent is `entries_path`, protected by `entries_password`: that
    password is in this answer only, and is kept as the app's `ADMIN_PASSWORD` secret. No AI call.
    Audited as `container.starter` (never the password).

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ContainerStarterLaunch):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContainerStarterResult | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
