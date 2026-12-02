from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.ops_digest_report import OpsDigestReport
from ...models.report_digest_response_201 import ReportDigestResponse201
from ...types import Response


def _get_kwargs(
    *,
    body: OpsDigestReport,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ops/digests",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ReportDigestResponse201 | None:
    if response.status_code == 201:
        response_201 = ReportDigestResponse201.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ReportDigestResponse201]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: OpsDigestReport,
) -> Response[Error | ReportDigestResponse201]:
    """Record an operator digest (CI only).

     The single writer behind `GET /v1/admin/digests`, called by `.github/workflows/dependency-
    digest.yml` and `.github/workflows/claude-health.yml` (through the reusable `digest-deliver.yml`).
    Same authentication as `POST /v1/ops/deploys`: a GitHub Actions OIDC ID token whose `repository`,
    `ref` and `workflow_ref` claims name this repository, its default branch and one of those two
    workflow files; any other workflow, repository or pull request is refused. The newest 180 digests of
    each kind are kept; older ones are deleted in the same transaction.

    Args:
        body (OpsDigestReport):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ReportDigestResponse201]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: OpsDigestReport,
) -> Error | ReportDigestResponse201 | None:
    """Record an operator digest (CI only).

     The single writer behind `GET /v1/admin/digests`, called by `.github/workflows/dependency-
    digest.yml` and `.github/workflows/claude-health.yml` (through the reusable `digest-deliver.yml`).
    Same authentication as `POST /v1/ops/deploys`: a GitHub Actions OIDC ID token whose `repository`,
    `ref` and `workflow_ref` claims name this repository, its default branch and one of those two
    workflow files; any other workflow, repository or pull request is refused. The newest 180 digests of
    each kind are kept; older ones are deleted in the same transaction.

    Args:
        body (OpsDigestReport):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ReportDigestResponse201
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: OpsDigestReport,
) -> Response[Error | ReportDigestResponse201]:
    """Record an operator digest (CI only).

     The single writer behind `GET /v1/admin/digests`, called by `.github/workflows/dependency-
    digest.yml` and `.github/workflows/claude-health.yml` (through the reusable `digest-deliver.yml`).
    Same authentication as `POST /v1/ops/deploys`: a GitHub Actions OIDC ID token whose `repository`,
    `ref` and `workflow_ref` claims name this repository, its default branch and one of those two
    workflow files; any other workflow, repository or pull request is refused. The newest 180 digests of
    each kind are kept; older ones are deleted in the same transaction.

    Args:
        body (OpsDigestReport):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ReportDigestResponse201]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: OpsDigestReport,
) -> Error | ReportDigestResponse201 | None:
    """Record an operator digest (CI only).

     The single writer behind `GET /v1/admin/digests`, called by `.github/workflows/dependency-
    digest.yml` and `.github/workflows/claude-health.yml` (through the reusable `digest-deliver.yml`).
    Same authentication as `POST /v1/ops/deploys`: a GitHub Actions OIDC ID token whose `repository`,
    `ref` and `workflow_ref` claims name this repository, its default branch and one of those two
    workflow files; any other workflow, repository or pull request is refused. The newest 180 digests of
    each kind are kept; older ones are deleted in the same transaction.

    Args:
        body (OpsDigestReport):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ReportDigestResponse201
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
