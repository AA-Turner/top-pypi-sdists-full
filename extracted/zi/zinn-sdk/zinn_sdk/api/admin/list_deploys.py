from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_deploys_response_200 import ListDeploysResponse200
from ...models.list_deploys_verdict import ListDeploysVerdict
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    verdict: ListDeploysVerdict | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_verdict: str | Unset = UNSET
    if not isinstance(verdict, Unset):
        json_verdict = verdict.value

    params["verdict"] = json_verdict

    params["cursor"] = cursor

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/deploys",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListDeploysResponse200 | None:
    if response.status_code == 200:
        response_200 = ListDeploysResponse200.from_dict(response.json())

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
) -> Response[Error | ListDeploysResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    verdict: ListDeploysVerdict | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[Error | ListDeploysResponse200]:
    """Deploy and rollback history (staff, platform-wide).

     What shipped, whether the post-deploy check said the shop still worked, and whether it was reverted
    - newest first. Requires staff + `ops.deploys.read`.

    **Read-only, and that is a decision rather than a phase.** There is no redeploy and no roll-back-now
    action in v1: a button that rolls production is a separate authority (`ops.deploys.rollback`) and
    must not arrive as a side effect of a visibility feature (docs/68 section 1).

    The `argo` block beside the rows is Argo CD's state **right now**, not the state after any one of
    these deploys - `argocd_app_info` carries no revision label, so a per-row sync column would be a lie
    that reads as a fact. When Prometheus cannot be read, `argo.available` is `false` and
    `unavailable_reason` says so; an empty app list is never rendered as "everything is synced".

    Rows carry no secrets, no kubeconfig, no rendered manifests and no customer hostnames - only the
    commit, the images Git pins at it, and the verdict.

    Args:
        verdict (ListDeploysVerdict | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListDeploysResponse200]
    """

    kwargs = _get_kwargs(
        verdict=verdict,
        cursor=cursor,
        limit=limit,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    verdict: ListDeploysVerdict | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Error | ListDeploysResponse200 | None:
    """Deploy and rollback history (staff, platform-wide).

     What shipped, whether the post-deploy check said the shop still worked, and whether it was reverted
    - newest first. Requires staff + `ops.deploys.read`.

    **Read-only, and that is a decision rather than a phase.** There is no redeploy and no roll-back-now
    action in v1: a button that rolls production is a separate authority (`ops.deploys.rollback`) and
    must not arrive as a side effect of a visibility feature (docs/68 section 1).

    The `argo` block beside the rows is Argo CD's state **right now**, not the state after any one of
    these deploys - `argocd_app_info` carries no revision label, so a per-row sync column would be a lie
    that reads as a fact. When Prometheus cannot be read, `argo.available` is `false` and
    `unavailable_reason` says so; an empty app list is never rendered as "everything is synced".

    Rows carry no secrets, no kubeconfig, no rendered manifests and no customer hostnames - only the
    commit, the images Git pins at it, and the verdict.

    Args:
        verdict (ListDeploysVerdict | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListDeploysResponse200
    """

    return sync_detailed(
        client=client,
        verdict=verdict,
        cursor=cursor,
        limit=limit,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    verdict: ListDeploysVerdict | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[Error | ListDeploysResponse200]:
    """Deploy and rollback history (staff, platform-wide).

     What shipped, whether the post-deploy check said the shop still worked, and whether it was reverted
    - newest first. Requires staff + `ops.deploys.read`.

    **Read-only, and that is a decision rather than a phase.** There is no redeploy and no roll-back-now
    action in v1: a button that rolls production is a separate authority (`ops.deploys.rollback`) and
    must not arrive as a side effect of a visibility feature (docs/68 section 1).

    The `argo` block beside the rows is Argo CD's state **right now**, not the state after any one of
    these deploys - `argocd_app_info` carries no revision label, so a per-row sync column would be a lie
    that reads as a fact. When Prometheus cannot be read, `argo.available` is `false` and
    `unavailable_reason` says so; an empty app list is never rendered as "everything is synced".

    Rows carry no secrets, no kubeconfig, no rendered manifests and no customer hostnames - only the
    commit, the images Git pins at it, and the verdict.

    Args:
        verdict (ListDeploysVerdict | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListDeploysResponse200]
    """

    kwargs = _get_kwargs(
        verdict=verdict,
        cursor=cursor,
        limit=limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    verdict: ListDeploysVerdict | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Error | ListDeploysResponse200 | None:
    """Deploy and rollback history (staff, platform-wide).

     What shipped, whether the post-deploy check said the shop still worked, and whether it was reverted
    - newest first. Requires staff + `ops.deploys.read`.

    **Read-only, and that is a decision rather than a phase.** There is no redeploy and no roll-back-now
    action in v1: a button that rolls production is a separate authority (`ops.deploys.rollback`) and
    must not arrive as a side effect of a visibility feature (docs/68 section 1).

    The `argo` block beside the rows is Argo CD's state **right now**, not the state after any one of
    these deploys - `argocd_app_info` carries no revision label, so a per-row sync column would be a lie
    that reads as a fact. When Prometheus cannot be read, `argo.available` is `false` and
    `unavailable_reason` says so; an empty app list is never rendered as "everything is synced".

    Rows carry no secrets, no kubeconfig, no rendered manifests and no customer hostnames - only the
    commit, the images Git pins at it, and the verdict.

    Args:
        verdict (ListDeploysVerdict | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListDeploysResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            verdict=verdict,
            cursor=cursor,
            limit=limit,
        )
    ).parsed
