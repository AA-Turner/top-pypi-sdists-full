from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.read_public_web_cost_settings_response_200 import ReadPublicWebCostSettingsResponse200
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ops/public-web-cost-settings",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ReadPublicWebCostSettingsResponse200 | None:
    if response.status_code == 200:
        response_200 = ReadPublicWebCostSettingsResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ReadPublicWebCostSettingsResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ReadPublicWebCostSettingsResponse200]:
    """The public website's cost alert thresholds, for the daily cost check (CI only).

     Read by `.github/workflows/public-web-cost-watch.yml` (docs/815 section 8). Same authentication as
    `POST /v1/ops/digests`: a GitHub Actions OIDC ID token whose `repository`, `ref` and `workflow_ref`
    claims name this repository, its default branch and that one workflow file. Read-only: no workflow
    can change a threshold.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ReadPublicWebCostSettingsResponse200]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | ReadPublicWebCostSettingsResponse200 | None:
    """The public website's cost alert thresholds, for the daily cost check (CI only).

     Read by `.github/workflows/public-web-cost-watch.yml` (docs/815 section 8). Same authentication as
    `POST /v1/ops/digests`: a GitHub Actions OIDC ID token whose `repository`, `ref` and `workflow_ref`
    claims name this repository, its default branch and that one workflow file. Read-only: no workflow
    can change a threshold.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ReadPublicWebCostSettingsResponse200
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ReadPublicWebCostSettingsResponse200]:
    """The public website's cost alert thresholds, for the daily cost check (CI only).

     Read by `.github/workflows/public-web-cost-watch.yml` (docs/815 section 8). Same authentication as
    `POST /v1/ops/digests`: a GitHub Actions OIDC ID token whose `repository`, `ref` and `workflow_ref`
    claims name this repository, its default branch and that one workflow file. Read-only: no workflow
    can change a threshold.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ReadPublicWebCostSettingsResponse200]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | ReadPublicWebCostSettingsResponse200 | None:
    """The public website's cost alert thresholds, for the daily cost check (CI only).

     Read by `.github/workflows/public-web-cost-watch.yml` (docs/815 section 8). Same authentication as
    `POST /v1/ops/digests`: a GitHub Actions OIDC ID token whose `repository`, `ref` and `workflow_ref`
    claims name this repository, its default branch and that one workflow file. Read-only: no workflow
    can change a threshold.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ReadPublicWebCostSettingsResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
