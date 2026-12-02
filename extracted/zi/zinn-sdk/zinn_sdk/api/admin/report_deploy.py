from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.deploy_report import DeployReport
from ...models.error import Error
from ...models.report_deploy_response_200 import ReportDeployResponse200
from ...models.report_deploy_response_201 import ReportDeployResponse201
from ...types import Response


def _get_kwargs(
    *,
    body: DeployReport,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ops/deploys",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ReportDeployResponse200 | ReportDeployResponse201 | None:
    if response.status_code == 200:
        response_200 = ReportDeployResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 201:
        response_201 = ReportDeployResponse201.from_dict(response.json())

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
) -> Response[Error | ReportDeployResponse200 | ReportDeployResponse201]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: DeployReport,
) -> Response[Error | ReportDeployResponse200 | ReportDeployResponse201]:
    """Record a deploy and its verification verdict (CI and the build box only).

     The single writer behind `GET /v1/admin/deploys`, called by `.github/workflows/auto-rollback.yml`
    and, since direct-to-main deploys go out from the build box, by `scripts/deploy-window.sh` after the
    engine leg's live checks (`healthy` on pass, `broken` on a red). Idempotent on `commit_sha`: the
    workflow reports `pending` when it starts probing and the verdict when it finishes, and both land on
    the same row.

    **Two machine credentials, each admitted here and nowhere else.** (1) A GitHub Actions OIDC ID
    token, as below. (2) The build box's deploy-report token: a Bearer value with the `zdr_` prefix,
    held in Vault (`secret/platform/ops/box-deploy-report`), compared in constant time, refused on every
    other route, and audit-logged as `box:deploy-window`. An unconfigured server refuses every box
    report (401).

    **Not a staff route and not reachable with any human credential.** Authentication is a **GitHub
    Actions OIDC ID token** - no stored secret exists to leak or rotate. The engine verifies the
    signature against GitHub's JWKS and then requires the `repository`, `ref` and `workflow_ref` claims
    to name this repository, its default branch and that one workflow file. A token minted by any other
    workflow, any other repository, or a pull request (including from a fork) is refused.

    The engine cannot gather this itself: the repository is private, the Argo CD API is behind
    Cloudflare Access, and the engine's ServiceAccount deliberately carries no Kubernetes credential.

    Args:
        body (DeployReport): What `auto-rollback.yml` posts. Idempotent on `commit_sha`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ReportDeployResponse200 | ReportDeployResponse201]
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
    body: DeployReport,
) -> Error | ReportDeployResponse200 | ReportDeployResponse201 | None:
    """Record a deploy and its verification verdict (CI and the build box only).

     The single writer behind `GET /v1/admin/deploys`, called by `.github/workflows/auto-rollback.yml`
    and, since direct-to-main deploys go out from the build box, by `scripts/deploy-window.sh` after the
    engine leg's live checks (`healthy` on pass, `broken` on a red). Idempotent on `commit_sha`: the
    workflow reports `pending` when it starts probing and the verdict when it finishes, and both land on
    the same row.

    **Two machine credentials, each admitted here and nowhere else.** (1) A GitHub Actions OIDC ID
    token, as below. (2) The build box's deploy-report token: a Bearer value with the `zdr_` prefix,
    held in Vault (`secret/platform/ops/box-deploy-report`), compared in constant time, refused on every
    other route, and audit-logged as `box:deploy-window`. An unconfigured server refuses every box
    report (401).

    **Not a staff route and not reachable with any human credential.** Authentication is a **GitHub
    Actions OIDC ID token** - no stored secret exists to leak or rotate. The engine verifies the
    signature against GitHub's JWKS and then requires the `repository`, `ref` and `workflow_ref` claims
    to name this repository, its default branch and that one workflow file. A token minted by any other
    workflow, any other repository, or a pull request (including from a fork) is refused.

    The engine cannot gather this itself: the repository is private, the Argo CD API is behind
    Cloudflare Access, and the engine's ServiceAccount deliberately carries no Kubernetes credential.

    Args:
        body (DeployReport): What `auto-rollback.yml` posts. Idempotent on `commit_sha`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ReportDeployResponse200 | ReportDeployResponse201
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: DeployReport,
) -> Response[Error | ReportDeployResponse200 | ReportDeployResponse201]:
    """Record a deploy and its verification verdict (CI and the build box only).

     The single writer behind `GET /v1/admin/deploys`, called by `.github/workflows/auto-rollback.yml`
    and, since direct-to-main deploys go out from the build box, by `scripts/deploy-window.sh` after the
    engine leg's live checks (`healthy` on pass, `broken` on a red). Idempotent on `commit_sha`: the
    workflow reports `pending` when it starts probing and the verdict when it finishes, and both land on
    the same row.

    **Two machine credentials, each admitted here and nowhere else.** (1) A GitHub Actions OIDC ID
    token, as below. (2) The build box's deploy-report token: a Bearer value with the `zdr_` prefix,
    held in Vault (`secret/platform/ops/box-deploy-report`), compared in constant time, refused on every
    other route, and audit-logged as `box:deploy-window`. An unconfigured server refuses every box
    report (401).

    **Not a staff route and not reachable with any human credential.** Authentication is a **GitHub
    Actions OIDC ID token** - no stored secret exists to leak or rotate. The engine verifies the
    signature against GitHub's JWKS and then requires the `repository`, `ref` and `workflow_ref` claims
    to name this repository, its default branch and that one workflow file. A token minted by any other
    workflow, any other repository, or a pull request (including from a fork) is refused.

    The engine cannot gather this itself: the repository is private, the Argo CD API is behind
    Cloudflare Access, and the engine's ServiceAccount deliberately carries no Kubernetes credential.

    Args:
        body (DeployReport): What `auto-rollback.yml` posts. Idempotent on `commit_sha`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ReportDeployResponse200 | ReportDeployResponse201]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: DeployReport,
) -> Error | ReportDeployResponse200 | ReportDeployResponse201 | None:
    """Record a deploy and its verification verdict (CI and the build box only).

     The single writer behind `GET /v1/admin/deploys`, called by `.github/workflows/auto-rollback.yml`
    and, since direct-to-main deploys go out from the build box, by `scripts/deploy-window.sh` after the
    engine leg's live checks (`healthy` on pass, `broken` on a red). Idempotent on `commit_sha`: the
    workflow reports `pending` when it starts probing and the verdict when it finishes, and both land on
    the same row.

    **Two machine credentials, each admitted here and nowhere else.** (1) A GitHub Actions OIDC ID
    token, as below. (2) The build box's deploy-report token: a Bearer value with the `zdr_` prefix,
    held in Vault (`secret/platform/ops/box-deploy-report`), compared in constant time, refused on every
    other route, and audit-logged as `box:deploy-window`. An unconfigured server refuses every box
    report (401).

    **Not a staff route and not reachable with any human credential.** Authentication is a **GitHub
    Actions OIDC ID token** - no stored secret exists to leak or rotate. The engine verifies the
    signature against GitHub's JWKS and then requires the `repository`, `ref` and `workflow_ref` claims
    to name this repository, its default branch and that one workflow file. A token minted by any other
    workflow, any other repository, or a pull request (including from a fork) is refused.

    The engine cannot gather this itself: the repository is private, the Argo CD API is behind
    Cloudflare Access, and the engine's ServiceAccount deliberately carries no Kubernetes credential.

    Args:
        body (DeployReport): What `auto-rollback.yml` posts. Idempotent on `commit_sha`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ReportDeployResponse200 | ReportDeployResponse201
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
