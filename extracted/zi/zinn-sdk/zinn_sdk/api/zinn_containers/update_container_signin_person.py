from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.container_signin_person import ContainerSigninPerson
from ...models.error import Error
from ...models.update_container_signin_person_body import UpdateContainerSigninPersonBody
from ...types import Response


def _get_kwargs(
    app_id: UUID,
    person_id: UUID,
    *,
    body: UpdateContainerSigninPersonBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/containers/{app_id}/signin/people/{person_id}".format(
            app_id=quote(str(app_id), safe=""),
            person_id=quote(str(person_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ContainerSigninPerson | Error | None:
    if response.status_code == 200:
        response_200 = ContainerSigninPerson.from_dict(response.json())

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
) -> Response[ContainerSigninPerson | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    app_id: UUID,
    person_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UpdateContainerSigninPersonBody,
) -> Response[ContainerSigninPerson | Error]:
    """Block or unblock a person.

     Gated on `hosting.deploy.manage`. Blocking ends the person's sessions; the app stops seeing them as
    signed in within 15 minutes.

    Args:
        app_id (UUID):
        person_id (UUID):
        body (UpdateContainerSigninPersonBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContainerSigninPerson | Error]
    """

    kwargs = _get_kwargs(
        app_id=app_id,
        person_id=person_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    app_id: UUID,
    person_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UpdateContainerSigninPersonBody,
) -> ContainerSigninPerson | Error | None:
    """Block or unblock a person.

     Gated on `hosting.deploy.manage`. Blocking ends the person's sessions; the app stops seeing them as
    signed in within 15 minutes.

    Args:
        app_id (UUID):
        person_id (UUID):
        body (UpdateContainerSigninPersonBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContainerSigninPerson | Error
    """

    return sync_detailed(
        app_id=app_id,
        person_id=person_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    app_id: UUID,
    person_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UpdateContainerSigninPersonBody,
) -> Response[ContainerSigninPerson | Error]:
    """Block or unblock a person.

     Gated on `hosting.deploy.manage`. Blocking ends the person's sessions; the app stops seeing them as
    signed in within 15 minutes.

    Args:
        app_id (UUID):
        person_id (UUID):
        body (UpdateContainerSigninPersonBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContainerSigninPerson | Error]
    """

    kwargs = _get_kwargs(
        app_id=app_id,
        person_id=person_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    app_id: UUID,
    person_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UpdateContainerSigninPersonBody,
) -> ContainerSigninPerson | Error | None:
    """Block or unblock a person.

     Gated on `hosting.deploy.manage`. Blocking ends the person's sessions; the app stops seeing them as
    signed in within 15 minutes.

    Args:
        app_id (UUID):
        person_id (UUID):
        body (UpdateContainerSigninPersonBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContainerSigninPerson | Error
    """

    return (
        await asyncio_detailed(
            app_id=app_id,
            person_id=person_id,
            client=client,
            body=body,
        )
    ).parsed
