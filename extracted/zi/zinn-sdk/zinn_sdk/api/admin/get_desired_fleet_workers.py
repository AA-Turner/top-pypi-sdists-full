from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_desired_fleet_workers_response_200 import GetDesiredFleetWorkersResponse200
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/fleet/desired-workers",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GetDesiredFleetWorkersResponse200 | None:
    if response.status_code == 200:
        response_200 = GetDesiredFleetWorkersResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | GetDesiredFleetWorkersResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | GetDesiredFleetWorkersResponse200]:
    """The fleet Terraform should build (staff).

     The desired `var.workers` map for `infra/fleet-dev`, in that root's exact shape, so
    `.github/workflows/fleet-apply.yml` can write the body straight to `workers.auto.tfvars.json` with
    no translation step — a translation step is where a field gets dropped and a machine is built to a
    spec nobody chose.

    **Every declared worker PLUS every live add-server request.** That union is what makes an unattended
    apply purely additive: a declared worker is a box that exists, so it must stay in the map or the
    next plan would DESTROY it, and a live request is the box the apply exists to create. `server_type`
    is deliberately absent — the root defaults it, and that default carries the validation refusing
    `cx23` (D1181).

    **Auth: staff + `fleet.view`, OR a GitHub Actions OIDC token from `fleet-apply.yml`.** An API key
    cannot read this and no scope changes that — an API-key principal has no memberships, so it is never
    staff, and `require_staff` refuses it however the key is scoped (docs/06 §1a). The workflow
    therefore presents a short-lived OIDC token verified against GitHub's JWKS and narrowed to this
    repository, `refs/heads/main` and that one workflow file — there is no stored credential on either
    side.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetDesiredFleetWorkersResponse200]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | GetDesiredFleetWorkersResponse200 | None:
    """The fleet Terraform should build (staff).

     The desired `var.workers` map for `infra/fleet-dev`, in that root's exact shape, so
    `.github/workflows/fleet-apply.yml` can write the body straight to `workers.auto.tfvars.json` with
    no translation step — a translation step is where a field gets dropped and a machine is built to a
    spec nobody chose.

    **Every declared worker PLUS every live add-server request.** That union is what makes an unattended
    apply purely additive: a declared worker is a box that exists, so it must stay in the map or the
    next plan would DESTROY it, and a live request is the box the apply exists to create. `server_type`
    is deliberately absent — the root defaults it, and that default carries the validation refusing
    `cx23` (D1181).

    **Auth: staff + `fleet.view`, OR a GitHub Actions OIDC token from `fleet-apply.yml`.** An API key
    cannot read this and no scope changes that — an API-key principal has no memberships, so it is never
    staff, and `require_staff` refuses it however the key is scoped (docs/06 §1a). The workflow
    therefore presents a short-lived OIDC token verified against GitHub's JWKS and narrowed to this
    repository, `refs/heads/main` and that one workflow file — there is no stored credential on either
    side.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetDesiredFleetWorkersResponse200
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | GetDesiredFleetWorkersResponse200]:
    """The fleet Terraform should build (staff).

     The desired `var.workers` map for `infra/fleet-dev`, in that root's exact shape, so
    `.github/workflows/fleet-apply.yml` can write the body straight to `workers.auto.tfvars.json` with
    no translation step — a translation step is where a field gets dropped and a machine is built to a
    spec nobody chose.

    **Every declared worker PLUS every live add-server request.** That union is what makes an unattended
    apply purely additive: a declared worker is a box that exists, so it must stay in the map or the
    next plan would DESTROY it, and a live request is the box the apply exists to create. `server_type`
    is deliberately absent — the root defaults it, and that default carries the validation refusing
    `cx23` (D1181).

    **Auth: staff + `fleet.view`, OR a GitHub Actions OIDC token from `fleet-apply.yml`.** An API key
    cannot read this and no scope changes that — an API-key principal has no memberships, so it is never
    staff, and `require_staff` refuses it however the key is scoped (docs/06 §1a). The workflow
    therefore presents a short-lived OIDC token verified against GitHub's JWKS and narrowed to this
    repository, `refs/heads/main` and that one workflow file — there is no stored credential on either
    side.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetDesiredFleetWorkersResponse200]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | GetDesiredFleetWorkersResponse200 | None:
    """The fleet Terraform should build (staff).

     The desired `var.workers` map for `infra/fleet-dev`, in that root's exact shape, so
    `.github/workflows/fleet-apply.yml` can write the body straight to `workers.auto.tfvars.json` with
    no translation step — a translation step is where a field gets dropped and a machine is built to a
    spec nobody chose.

    **Every declared worker PLUS every live add-server request.** That union is what makes an unattended
    apply purely additive: a declared worker is a box that exists, so it must stay in the map or the
    next plan would DESTROY it, and a live request is the box the apply exists to create. `server_type`
    is deliberately absent — the root defaults it, and that default carries the validation refusing
    `cx23` (D1181).

    **Auth: staff + `fleet.view`, OR a GitHub Actions OIDC token from `fleet-apply.yml`.** An API key
    cannot read this and no scope changes that — an API-key principal has no memberships, so it is never
    staff, and `require_staff` refuses it however the key is scoped (docs/06 §1a). The workflow
    therefore presents a short-lived OIDC token verified against GitHub's JWKS and narrowed to this
    repository, `refs/heads/main` and that one workflow file — there is no stored credential on either
    side.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetDesiredFleetWorkersResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
