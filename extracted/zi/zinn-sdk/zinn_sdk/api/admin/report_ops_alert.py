from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.ops_alert_report import OpsAlertReport
from ...models.report_ops_alert_response_200 import ReportOpsAlertResponse200
from ...types import Response


def _get_kwargs(
    *,
    body: OpsAlertReport,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ops/alerts",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ReportOpsAlertResponse200 | None:
    if response.status_code == 200:
        response_200 = ReportOpsAlertResponse200.from_dict(response.json())

        return response_200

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
) -> Response[Error | ReportOpsAlertResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: OpsAlertReport,
) -> Response[Error | ReportOpsAlertResponse200]:
    """Report a monitored condition to the operator alert inbox (CI only).

     The writer behind `GET /v1/admin/ops-alerts` for the monitors still on GitHub Actions, called by the
    reusable `.github/workflows/alert-issue.yml` with its own inputs (`marker`, `title`, `body`,
    `severity`). `ok` resolves the condition's open alert; `warn`/`crit` opens, reopens or rewrites it.
    GitHub Actions OIDC only: the token's `job_workflow_ref` must be `alert-issue.yml` on the default
    branch, and its `repository` and `ref` claims this repository's default branch; any other job,
    repository or pull request is refused. No GitHub issue is ever filed.

    Args:
        body (OpsAlertReport):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ReportOpsAlertResponse200]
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
    body: OpsAlertReport,
) -> Error | ReportOpsAlertResponse200 | None:
    """Report a monitored condition to the operator alert inbox (CI only).

     The writer behind `GET /v1/admin/ops-alerts` for the monitors still on GitHub Actions, called by the
    reusable `.github/workflows/alert-issue.yml` with its own inputs (`marker`, `title`, `body`,
    `severity`). `ok` resolves the condition's open alert; `warn`/`crit` opens, reopens or rewrites it.
    GitHub Actions OIDC only: the token's `job_workflow_ref` must be `alert-issue.yml` on the default
    branch, and its `repository` and `ref` claims this repository's default branch; any other job,
    repository or pull request is refused. No GitHub issue is ever filed.

    Args:
        body (OpsAlertReport):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ReportOpsAlertResponse200
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: OpsAlertReport,
) -> Response[Error | ReportOpsAlertResponse200]:
    """Report a monitored condition to the operator alert inbox (CI only).

     The writer behind `GET /v1/admin/ops-alerts` for the monitors still on GitHub Actions, called by the
    reusable `.github/workflows/alert-issue.yml` with its own inputs (`marker`, `title`, `body`,
    `severity`). `ok` resolves the condition's open alert; `warn`/`crit` opens, reopens or rewrites it.
    GitHub Actions OIDC only: the token's `job_workflow_ref` must be `alert-issue.yml` on the default
    branch, and its `repository` and `ref` claims this repository's default branch; any other job,
    repository or pull request is refused. No GitHub issue is ever filed.

    Args:
        body (OpsAlertReport):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ReportOpsAlertResponse200]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: OpsAlertReport,
) -> Error | ReportOpsAlertResponse200 | None:
    """Report a monitored condition to the operator alert inbox (CI only).

     The writer behind `GET /v1/admin/ops-alerts` for the monitors still on GitHub Actions, called by the
    reusable `.github/workflows/alert-issue.yml` with its own inputs (`marker`, `title`, `body`,
    `severity`). `ok` resolves the condition's open alert; `warn`/`crit` opens, reopens or rewrites it.
    GitHub Actions OIDC only: the token's `job_workflow_ref` must be `alert-issue.yml` on the default
    branch, and its `repository` and `ref` claims this repository's default branch; any other job,
    repository or pull request is refused. No GitHub issue is ever filed.

    Args:
        body (OpsAlertReport):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ReportOpsAlertResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
