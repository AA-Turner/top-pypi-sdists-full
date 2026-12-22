from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_container_checks_response_200 import ListContainerChecksResponse200
from ...types import Response


def _get_kwargs(
    app_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/containers/{app_id}/checks".format(
            app_id=quote(str(app_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListContainerChecksResponse200 | None:
    if response.status_code == 200:
        response_200 = ListContainerChecksResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ListContainerChecksResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListContainerChecksResponse200]:
    """The checks of a container app (packages, a real browser walk, speed and accessibility).

     Gated on `sites.view`. One row per check kind. `dependencies`: the app's lockfiles (package-
    lock.json, requirements.txt, poetry.lock, composer.lock) read from the commit of its newest
    successful build, every pinned package looked up in the public advisory database and every direct
    package in its public registry (also: a direct package whose name is one typo away from a very
    popular one). It is re-run after every successful build, daily, and on `checks/recheck`. `unknown`
    means it could not check (an image app, an unreadable repository, no lockfile, or the advisory
    database did not answer), never "no problems". A new advisory raises one
    `compute.container_advisories_found` notification per app per new set. `browser` renders the home
    page and up to four of its own links on a phone and a desktop screen and records HTTP status,
    console errors, uncaught errors and failed requests; `speed` runs Lighthouse once on the home page.
    Both re-run after every successful build, on `checks/recheck` (about a minute later) and weekly.

    Args:
        app_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListContainerChecksResponse200]
    """

    kwargs = _get_kwargs(
        app_id=app_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | ListContainerChecksResponse200 | None:
    """The checks of a container app (packages, a real browser walk, speed and accessibility).

     Gated on `sites.view`. One row per check kind. `dependencies`: the app's lockfiles (package-
    lock.json, requirements.txt, poetry.lock, composer.lock) read from the commit of its newest
    successful build, every pinned package looked up in the public advisory database and every direct
    package in its public registry (also: a direct package whose name is one typo away from a very
    popular one). It is re-run after every successful build, daily, and on `checks/recheck`. `unknown`
    means it could not check (an image app, an unreadable repository, no lockfile, or the advisory
    database did not answer), never "no problems". A new advisory raises one
    `compute.container_advisories_found` notification per app per new set. `browser` renders the home
    page and up to four of its own links on a phone and a desktop screen and records HTTP status,
    console errors, uncaught errors and failed requests; `speed` runs Lighthouse once on the home page.
    Both re-run after every successful build, on `checks/recheck` (about a minute later) and weekly.

    Args:
        app_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListContainerChecksResponse200
    """

    return sync_detailed(
        app_id=app_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListContainerChecksResponse200]:
    """The checks of a container app (packages, a real browser walk, speed and accessibility).

     Gated on `sites.view`. One row per check kind. `dependencies`: the app's lockfiles (package-
    lock.json, requirements.txt, poetry.lock, composer.lock) read from the commit of its newest
    successful build, every pinned package looked up in the public advisory database and every direct
    package in its public registry (also: a direct package whose name is one typo away from a very
    popular one). It is re-run after every successful build, daily, and on `checks/recheck`. `unknown`
    means it could not check (an image app, an unreadable repository, no lockfile, or the advisory
    database did not answer), never "no problems". A new advisory raises one
    `compute.container_advisories_found` notification per app per new set. `browser` renders the home
    page and up to four of its own links on a phone and a desktop screen and records HTTP status,
    console errors, uncaught errors and failed requests; `speed` runs Lighthouse once on the home page.
    Both re-run after every successful build, on `checks/recheck` (about a minute later) and weekly.

    Args:
        app_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListContainerChecksResponse200]
    """

    kwargs = _get_kwargs(
        app_id=app_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | ListContainerChecksResponse200 | None:
    """The checks of a container app (packages, a real browser walk, speed and accessibility).

     Gated on `sites.view`. One row per check kind. `dependencies`: the app's lockfiles (package-
    lock.json, requirements.txt, poetry.lock, composer.lock) read from the commit of its newest
    successful build, every pinned package looked up in the public advisory database and every direct
    package in its public registry (also: a direct package whose name is one typo away from a very
    popular one). It is re-run after every successful build, daily, and on `checks/recheck`. `unknown`
    means it could not check (an image app, an unreadable repository, no lockfile, or the advisory
    database did not answer), never "no problems". A new advisory raises one
    `compute.container_advisories_found` notification per app per new set. `browser` renders the home
    page and up to four of its own links on a phone and a desktop screen and records HTTP status,
    console errors, uncaught errors and failed requests; `speed` runs Lighthouse once on the home page.
    Both re-run after every successful build, on `checks/recheck` (about a minute later) and weekly.

    Args:
        app_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListContainerChecksResponse200
    """

    return (
        await asyncio_detailed(
            app_id=app_id,
            client=client,
        )
    ).parsed
