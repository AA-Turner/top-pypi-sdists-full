from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.container_app import ContainerApp
from ...models.deploy_trial_token import DeployTrialToken
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: DeployTrialToken,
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
        "url": "/v1/containers/trial/claim",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> ContainerApp | Error | None:
    if response.status_code == 200:
        response_200 = ContainerApp.from_dict(response.json())

        return response_200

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ContainerApp | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: DeployTrialToken,
    org_id: UUID | Unset = UNSET,
) -> Response[ContainerApp | Error]:
    """Keep a trial app - move it into your organisation.

     Gated on `hosting.deploy.manage` in the acting organisation (`X-Zinn-Org`). The app, its builds and
    releases move into that organisation and stop expiring; it takes one of the organisation's free plan
    subscriptions like any new app. With no free plan subscription to take, answers 402 `needs_plan`:
    order the free plan, then claim again with the same token. Audited as `container.trial_claim`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (DeployTrialToken):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContainerApp | Error]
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
    body: DeployTrialToken,
    org_id: UUID | Unset = UNSET,
) -> ContainerApp | Error | None:
    """Keep a trial app - move it into your organisation.

     Gated on `hosting.deploy.manage` in the acting organisation (`X-Zinn-Org`). The app, its builds and
    releases move into that organisation and stop expiring; it takes one of the organisation's free plan
    subscriptions like any new app. With no free plan subscription to take, answers 402 `needs_plan`:
    order the free plan, then claim again with the same token. Audited as `container.trial_claim`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (DeployTrialToken):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContainerApp | Error
    """

    return sync_detailed(
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: DeployTrialToken,
    org_id: UUID | Unset = UNSET,
) -> Response[ContainerApp | Error]:
    """Keep a trial app - move it into your organisation.

     Gated on `hosting.deploy.manage` in the acting organisation (`X-Zinn-Org`). The app, its builds and
    releases move into that organisation and stop expiring; it takes one of the organisation's free plan
    subscriptions like any new app. With no free plan subscription to take, answers 402 `needs_plan`:
    order the free plan, then claim again with the same token. Audited as `container.trial_claim`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (DeployTrialToken):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContainerApp | Error]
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
    body: DeployTrialToken,
    org_id: UUID | Unset = UNSET,
) -> ContainerApp | Error | None:
    """Keep a trial app - move it into your organisation.

     Gated on `hosting.deploy.manage` in the acting organisation (`X-Zinn-Org`). The app, its builds and
    releases move into that organisation and stop expiring; it takes one of the organisation's free plan
    subscriptions like any new app. With no free plan subscription to take, answers 402 `needs_plan`:
    order the free plan, then claim again with the same token. Audited as `container.trial_claim`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (DeployTrialToken):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContainerApp | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
