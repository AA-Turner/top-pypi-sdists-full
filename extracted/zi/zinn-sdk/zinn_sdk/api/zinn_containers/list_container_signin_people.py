from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.container_signin_people import ContainerSigninPeople
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    app_id: UUID,
    *,
    search: str | Unset = UNSET,
    after: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["search"] = search

    json_after: str | Unset = UNSET
    if not isinstance(after, Unset):
        json_after = str(after)
    params["after"] = json_after

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/containers/{app_id}/signin/people".format(
            app_id=quote(str(app_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ContainerSigninPeople | Error | None:
    if response.status_code == 200:
        response_200 = ContainerSigninPeople.from_dict(response.json())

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
) -> Response[ContainerSigninPeople | Error]:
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
    search: str | Unset = UNSET,
    after: UUID | Unset = UNSET,
) -> Response[ContainerSigninPeople | Error]:
    """The people who can sign in to the app.

     Gated on `hosting.deploy.manage`. Newest first, 50 at a time.

    Args:
        app_id (UUID):
        search (str | Unset):
        after (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContainerSigninPeople | Error]
    """

    kwargs = _get_kwargs(
        app_id=app_id,
        search=search,
        after=after,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    search: str | Unset = UNSET,
    after: UUID | Unset = UNSET,
) -> ContainerSigninPeople | Error | None:
    """The people who can sign in to the app.

     Gated on `hosting.deploy.manage`. Newest first, 50 at a time.

    Args:
        app_id (UUID):
        search (str | Unset):
        after (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContainerSigninPeople | Error
    """

    return sync_detailed(
        app_id=app_id,
        client=client,
        search=search,
        after=after,
    ).parsed


async def asyncio_detailed(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    search: str | Unset = UNSET,
    after: UUID | Unset = UNSET,
) -> Response[ContainerSigninPeople | Error]:
    """The people who can sign in to the app.

     Gated on `hosting.deploy.manage`. Newest first, 50 at a time.

    Args:
        app_id (UUID):
        search (str | Unset):
        after (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContainerSigninPeople | Error]
    """

    kwargs = _get_kwargs(
        app_id=app_id,
        search=search,
        after=after,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    search: str | Unset = UNSET,
    after: UUID | Unset = UNSET,
) -> ContainerSigninPeople | Error | None:
    """The people who can sign in to the app.

     Gated on `hosting.deploy.manage`. Newest first, 50 at a time.

    Args:
        app_id (UUID):
        search (str | Unset):
        after (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContainerSigninPeople | Error
    """

    return (
        await asyncio_detailed(
            app_id=app_id,
            client=client,
            search=search,
            after=after,
        )
    ).parsed
