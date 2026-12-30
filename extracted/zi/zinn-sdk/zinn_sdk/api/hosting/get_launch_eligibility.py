from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.launch_eligibility import LaunchEligibility
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    site_id: UUID | Unset = UNSET,
    app_id: UUID | Unset = UNSET,
    domain: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_site_id: str | Unset = UNSET
    if not isinstance(site_id, Unset):
        json_site_id = str(site_id)
    params["site_id"] = json_site_id

    json_app_id: str | Unset = UNSET
    if not isinstance(app_id, Unset):
        json_app_id = str(app_id)
    params["app_id"] = json_app_id

    params["domain"] = domain

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/launches/eligibility",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | LaunchEligibility | None:
    if response.status_code == 200:
        response_200 = LaunchEligibility.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | LaunchEligibility]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
    site_id: UUID | Unset = UNSET,
    app_id: UUID | Unset = UNSET,
    domain: str | Unset = UNSET,
) -> Response[Error | LaunchEligibility]:
    """Whether this site or app may ask for a launch.

     The first reason that says no, as a code. Needs `sites.view`.

    Args:
        site_id (UUID | Unset):
        app_id (UUID | Unset):
        domain (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | LaunchEligibility]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        app_id=app_id,
        domain=domain,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient,
    site_id: UUID | Unset = UNSET,
    app_id: UUID | Unset = UNSET,
    domain: str | Unset = UNSET,
) -> Error | LaunchEligibility | None:
    """Whether this site or app may ask for a launch.

     The first reason that says no, as a code. Needs `sites.view`.

    Args:
        site_id (UUID | Unset):
        app_id (UUID | Unset):
        domain (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | LaunchEligibility
    """

    return sync_detailed(
        client=client,
        site_id=site_id,
        app_id=app_id,
        domain=domain,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    site_id: UUID | Unset = UNSET,
    app_id: UUID | Unset = UNSET,
    domain: str | Unset = UNSET,
) -> Response[Error | LaunchEligibility]:
    """Whether this site or app may ask for a launch.

     The first reason that says no, as a code. Needs `sites.view`.

    Args:
        site_id (UUID | Unset):
        app_id (UUID | Unset):
        domain (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | LaunchEligibility]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        app_id=app_id,
        domain=domain,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient,
    site_id: UUID | Unset = UNSET,
    app_id: UUID | Unset = UNSET,
    domain: str | Unset = UNSET,
) -> Error | LaunchEligibility | None:
    """Whether this site or app may ask for a launch.

     The first reason that says no, as a code. Needs `sites.view`.

    Args:
        site_id (UUID | Unset):
        app_id (UUID | Unset):
        domain (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | LaunchEligibility
    """

    return (
        await asyncio_detailed(
            client=client,
            site_id=site_id,
            app_id=app_id,
            domain=domain,
        )
    ).parsed
