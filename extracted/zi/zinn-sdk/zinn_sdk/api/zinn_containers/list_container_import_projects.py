from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.container_import_project_list import ContainerImportProjectList
from ...models.container_import_token import ContainerImportToken
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: ContainerImportToken,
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
        "url": "/v1/containers/import/projects",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ContainerImportProjectList | Error | None:
    if response.status_code == 200:
        response_200 = ContainerImportProjectList.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())

        return response_400

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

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
) -> Response[ContainerImportProjectList | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ContainerImportToken,
    org_id: UUID | Unset = UNSET,
) -> Response[ContainerImportProjectList | Error]:
    """List the projects a Vercel, Netlify, Render or Heroku token can see.

     Gated on `hosting.deploy.manage` in the acting organisation (`X-Zinn-Org`). The token is the
    customer's own access token for the platform they are leaving; it travels in the body, is used for
    this one request and is never stored, logged or returned. `more` is true when the platform had more
    projects than the picker shows (5 pages of 100). A token the platform refuses answers 400
    `import_bad_token`; a platform that does not answer, 502 `import_unavailable`. Rate limited per
    caller.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ContainerImportToken):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContainerImportProjectList | Error]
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
    body: ContainerImportToken,
    org_id: UUID | Unset = UNSET,
) -> ContainerImportProjectList | Error | None:
    """List the projects a Vercel, Netlify, Render or Heroku token can see.

     Gated on `hosting.deploy.manage` in the acting organisation (`X-Zinn-Org`). The token is the
    customer's own access token for the platform they are leaving; it travels in the body, is used for
    this one request and is never stored, logged or returned. `more` is true when the platform had more
    projects than the picker shows (5 pages of 100). A token the platform refuses answers 400
    `import_bad_token`; a platform that does not answer, 502 `import_unavailable`. Rate limited per
    caller.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ContainerImportToken):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContainerImportProjectList | Error
    """

    return sync_detailed(
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ContainerImportToken,
    org_id: UUID | Unset = UNSET,
) -> Response[ContainerImportProjectList | Error]:
    """List the projects a Vercel, Netlify, Render or Heroku token can see.

     Gated on `hosting.deploy.manage` in the acting organisation (`X-Zinn-Org`). The token is the
    customer's own access token for the platform they are leaving; it travels in the body, is used for
    this one request and is never stored, logged or returned. `more` is true when the platform had more
    projects than the picker shows (5 pages of 100). A token the platform refuses answers 400
    `import_bad_token`; a platform that does not answer, 502 `import_unavailable`. Rate limited per
    caller.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ContainerImportToken):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContainerImportProjectList | Error]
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
    body: ContainerImportToken,
    org_id: UUID | Unset = UNSET,
) -> ContainerImportProjectList | Error | None:
    """List the projects a Vercel, Netlify, Render or Heroku token can see.

     Gated on `hosting.deploy.manage` in the acting organisation (`X-Zinn-Org`). The token is the
    customer's own access token for the platform they are leaving; it travels in the body, is used for
    this one request and is never stored, logged or returned. `more` is true when the platform had more
    projects than the picker shows (5 pages of 100). A token the platform refuses answers 400
    `import_bad_token`; a platform that does not answer, 502 `import_unavailable`. Rate limited per
    caller.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ContainerImportToken):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContainerImportProjectList | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
