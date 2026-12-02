from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.take_usage_census_response_200 import TakeUsageCensusResponse200
from ...models.usage_census_request import UsageCensusRequest
from ...types import Response


def _get_kwargs(
    *,
    body: UsageCensusRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ops/usage-census",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | TakeUsageCensusResponse200 | None:
    if response.status_code == 200:
        response_200 = TakeUsageCensusResponse200.from_dict(response.json())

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | TakeUsageCensusResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: UsageCensusRequest,
) -> Response[Error | TakeUsageCensusResponse200]:
    """Fleet-wide row counts per capability - has anyone ever used this? (CI only).

     The half of `docs/229-build-truth.md` that can return BAD news about a finished thing: a capability
    whose every layer exists and whose own tables are empty fleet-wide. Called by
    `.github/workflows/build-truth.yml`, which refuses to publish a figure without it.

    **Not a staff route and not reachable with any human credential.** Authentication is a **GitHub
    Actions OIDC ID token** - no stored secret exists to leak or rotate. The engine verifies the
    signature against GitHub's JWKS and then requires the `repository`, `ref` and `workflow_ref` claims
    to name this repository, its default branch and that one workflow file.

    **Why an endpoint rather than a credential in CI.** The question is cross-tenant, so it can only be
    answered on the connection whose role bypasses row-level security - and a CI job must never hold
    one. But CI does not need to be able to ASK; it needs the ANSWER, which is one integer per
    capability and no customer data. The privileged query stays inside the cluster.

    **Why POST for a read.** The capability registry lives in `scripts/`, outside the engine image's
    build context, so nothing this endpoint can execute is able to open it - the caller supplies its own
    population. Nothing here writes a row.

    It **refuses** rather than reporting zeros it cannot stand behind: a connection that cannot see
    across tenants returns `0` for everything, which reads as "nobody has ever used any of this". `503
    CENSUS_BLIND` says so instead.

    Args:
        body (UsageCensusRequest): The capability registry as the caller holds it - normally
            `scripts/build-truth/capabilities.json`. It travels in the request because it lives
            outside the engine image's build context, so a copy inside the image would be a second
            population that drifts from the first.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TakeUsageCensusResponse200]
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
    body: UsageCensusRequest,
) -> Error | TakeUsageCensusResponse200 | None:
    """Fleet-wide row counts per capability - has anyone ever used this? (CI only).

     The half of `docs/229-build-truth.md` that can return BAD news about a finished thing: a capability
    whose every layer exists and whose own tables are empty fleet-wide. Called by
    `.github/workflows/build-truth.yml`, which refuses to publish a figure without it.

    **Not a staff route and not reachable with any human credential.** Authentication is a **GitHub
    Actions OIDC ID token** - no stored secret exists to leak or rotate. The engine verifies the
    signature against GitHub's JWKS and then requires the `repository`, `ref` and `workflow_ref` claims
    to name this repository, its default branch and that one workflow file.

    **Why an endpoint rather than a credential in CI.** The question is cross-tenant, so it can only be
    answered on the connection whose role bypasses row-level security - and a CI job must never hold
    one. But CI does not need to be able to ASK; it needs the ANSWER, which is one integer per
    capability and no customer data. The privileged query stays inside the cluster.

    **Why POST for a read.** The capability registry lives in `scripts/`, outside the engine image's
    build context, so nothing this endpoint can execute is able to open it - the caller supplies its own
    population. Nothing here writes a row.

    It **refuses** rather than reporting zeros it cannot stand behind: a connection that cannot see
    across tenants returns `0` for everything, which reads as "nobody has ever used any of this". `503
    CENSUS_BLIND` says so instead.

    Args:
        body (UsageCensusRequest): The capability registry as the caller holds it - normally
            `scripts/build-truth/capabilities.json`. It travels in the request because it lives
            outside the engine image's build context, so a copy inside the image would be a second
            population that drifts from the first.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TakeUsageCensusResponse200
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: UsageCensusRequest,
) -> Response[Error | TakeUsageCensusResponse200]:
    """Fleet-wide row counts per capability - has anyone ever used this? (CI only).

     The half of `docs/229-build-truth.md` that can return BAD news about a finished thing: a capability
    whose every layer exists and whose own tables are empty fleet-wide. Called by
    `.github/workflows/build-truth.yml`, which refuses to publish a figure without it.

    **Not a staff route and not reachable with any human credential.** Authentication is a **GitHub
    Actions OIDC ID token** - no stored secret exists to leak or rotate. The engine verifies the
    signature against GitHub's JWKS and then requires the `repository`, `ref` and `workflow_ref` claims
    to name this repository, its default branch and that one workflow file.

    **Why an endpoint rather than a credential in CI.** The question is cross-tenant, so it can only be
    answered on the connection whose role bypasses row-level security - and a CI job must never hold
    one. But CI does not need to be able to ASK; it needs the ANSWER, which is one integer per
    capability and no customer data. The privileged query stays inside the cluster.

    **Why POST for a read.** The capability registry lives in `scripts/`, outside the engine image's
    build context, so nothing this endpoint can execute is able to open it - the caller supplies its own
    population. Nothing here writes a row.

    It **refuses** rather than reporting zeros it cannot stand behind: a connection that cannot see
    across tenants returns `0` for everything, which reads as "nobody has ever used any of this". `503
    CENSUS_BLIND` says so instead.

    Args:
        body (UsageCensusRequest): The capability registry as the caller holds it - normally
            `scripts/build-truth/capabilities.json`. It travels in the request because it lives
            outside the engine image's build context, so a copy inside the image would be a second
            population that drifts from the first.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TakeUsageCensusResponse200]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: UsageCensusRequest,
) -> Error | TakeUsageCensusResponse200 | None:
    """Fleet-wide row counts per capability - has anyone ever used this? (CI only).

     The half of `docs/229-build-truth.md` that can return BAD news about a finished thing: a capability
    whose every layer exists and whose own tables are empty fleet-wide. Called by
    `.github/workflows/build-truth.yml`, which refuses to publish a figure without it.

    **Not a staff route and not reachable with any human credential.** Authentication is a **GitHub
    Actions OIDC ID token** - no stored secret exists to leak or rotate. The engine verifies the
    signature against GitHub's JWKS and then requires the `repository`, `ref` and `workflow_ref` claims
    to name this repository, its default branch and that one workflow file.

    **Why an endpoint rather than a credential in CI.** The question is cross-tenant, so it can only be
    answered on the connection whose role bypasses row-level security - and a CI job must never hold
    one. But CI does not need to be able to ASK; it needs the ANSWER, which is one integer per
    capability and no customer data. The privileged query stays inside the cluster.

    **Why POST for a read.** The capability registry lives in `scripts/`, outside the engine image's
    build context, so nothing this endpoint can execute is able to open it - the caller supplies its own
    population. Nothing here writes a row.

    It **refuses** rather than reporting zeros it cannot stand behind: a connection that cannot see
    across tenants returns `0` for everything, which reads as "nobody has ever used any of this". `503
    CENSUS_BLIND` says so instead.

    Args:
        body (UsageCensusRequest): The capability registry as the caller holds it - normally
            `scripts/build-truth/capabilities.json`. It travels in the request because it lives
            outside the engine image's build context, so a copy inside the image would be a second
            population that drifts from the first.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TakeUsageCensusResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
