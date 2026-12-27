from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.container_import_request import ContainerImportRequest
from ...models.container_import_result import ContainerImportResult
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: ContainerImportRequest,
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
        "url": "/v1/containers/import",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ContainerImportResult | Error | None:
    if response.status_code == 201:
        response_201 = ContainerImportResult.from_dict(response.json())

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
) -> Response[ContainerImportResult | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ContainerImportRequest,
    org_id: UUID | Unset = UNSET,
) -> Response[ContainerImportResult | Error]:
    """Recreate one Vercel, Netlify, Render or Heroku project as a Zinn® Deploy app.

     Gated on `hosting.deploy.manage`. Reads the project's repository, production branch, production
    environment variables and custom domains with the customer's token (never stored), then creates the
    app on `plan` (stamped `source` = `import_<provider>`), saves every variable as a secret, and starts
    a `zinn:auto` build that deploys itself. Custom domains come over only on a paid plan; the rest are
    named in `domains_left`. Variables the platform would not reveal (Vercel "sensitive"), `PORT` and
    names a container cannot export are named in `env_to_set`. Heroku names no repository: send
    `git_url`, or the answer is 400 `import_needs_repo`. Audited as `container.import` (counts only,
    never a value or the token).

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ContainerImportRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContainerImportResult | Error]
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
    body: ContainerImportRequest,
    org_id: UUID | Unset = UNSET,
) -> ContainerImportResult | Error | None:
    """Recreate one Vercel, Netlify, Render or Heroku project as a Zinn® Deploy app.

     Gated on `hosting.deploy.manage`. Reads the project's repository, production branch, production
    environment variables and custom domains with the customer's token (never stored), then creates the
    app on `plan` (stamped `source` = `import_<provider>`), saves every variable as a secret, and starts
    a `zinn:auto` build that deploys itself. Custom domains come over only on a paid plan; the rest are
    named in `domains_left`. Variables the platform would not reveal (Vercel "sensitive"), `PORT` and
    names a container cannot export are named in `env_to_set`. Heroku names no repository: send
    `git_url`, or the answer is 400 `import_needs_repo`. Audited as `container.import` (counts only,
    never a value or the token).

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ContainerImportRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContainerImportResult | Error
    """

    return sync_detailed(
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ContainerImportRequest,
    org_id: UUID | Unset = UNSET,
) -> Response[ContainerImportResult | Error]:
    """Recreate one Vercel, Netlify, Render or Heroku project as a Zinn® Deploy app.

     Gated on `hosting.deploy.manage`. Reads the project's repository, production branch, production
    environment variables and custom domains with the customer's token (never stored), then creates the
    app on `plan` (stamped `source` = `import_<provider>`), saves every variable as a secret, and starts
    a `zinn:auto` build that deploys itself. Custom domains come over only on a paid plan; the rest are
    named in `domains_left`. Variables the platform would not reveal (Vercel "sensitive"), `PORT` and
    names a container cannot export are named in `env_to_set`. Heroku names no repository: send
    `git_url`, or the answer is 400 `import_needs_repo`. Audited as `container.import` (counts only,
    never a value or the token).

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ContainerImportRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContainerImportResult | Error]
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
    body: ContainerImportRequest,
    org_id: UUID | Unset = UNSET,
) -> ContainerImportResult | Error | None:
    """Recreate one Vercel, Netlify, Render or Heroku project as a Zinn® Deploy app.

     Gated on `hosting.deploy.manage`. Reads the project's repository, production branch, production
    environment variables and custom domains with the customer's token (never stored), then creates the
    app on `plan` (stamped `source` = `import_<provider>`), saves every variable as a secret, and starts
    a `zinn:auto` build that deploys itself. Custom domains come over only on a paid plan; the rest are
    named in `domains_left`. Variables the platform would not reveal (Vercel "sensitive"), `PORT` and
    names a container cannot export are named in `env_to_set`. Heroku names no repository: send
    `git_url`, or the answer is 400 `import_needs_repo`. Audited as `container.import` (counts only,
    never a value or the token).

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ContainerImportRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContainerImportResult | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
