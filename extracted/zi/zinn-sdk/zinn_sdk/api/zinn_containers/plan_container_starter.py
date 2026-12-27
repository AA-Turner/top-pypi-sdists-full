from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.container_starter_plan import ContainerStarterPlan
from ...models.container_starter_prompt import ContainerStarterPrompt
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: ContainerStarterPrompt,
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
        "url": "/v1/containers/starters/plan",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ContainerStarterPlan | Error | None:
    if response.status_code == 200:
        response_200 = ContainerStarterPlan.from_dict(response.json())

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

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ContainerStarterPlan | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ContainerStarterPrompt,
    org_id: UUID | Unset = UNSET,
) -> Response[ContainerStarterPlan | Error]:
    """Turn one sentence into the editable content of a small website.

     Gated on `hosting.deploy.manage` in the acting organisation (`X-Zinn-Org`). Creates nothing. Picks a
    kind (booking, contact, event, order or waitlist) and fills in short texts with one AI call on the
    organisation's own key or AI credit. `filled_by` says how: `ai`; `no_ai` when there is no key, no
    credit or the account is not in good standing; `unavailable` when the AI provider failed (`failure`
    names the kind of failure); `unreadable` when its answer could not be used. In the last three cases
    the content is an empty form to fill in by hand. Rate limited per caller.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ContainerStarterPrompt):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContainerStarterPlan | Error]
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
    body: ContainerStarterPrompt,
    org_id: UUID | Unset = UNSET,
) -> ContainerStarterPlan | Error | None:
    """Turn one sentence into the editable content of a small website.

     Gated on `hosting.deploy.manage` in the acting organisation (`X-Zinn-Org`). Creates nothing. Picks a
    kind (booking, contact, event, order or waitlist) and fills in short texts with one AI call on the
    organisation's own key or AI credit. `filled_by` says how: `ai`; `no_ai` when there is no key, no
    credit or the account is not in good standing; `unavailable` when the AI provider failed (`failure`
    names the kind of failure); `unreadable` when its answer could not be used. In the last three cases
    the content is an empty form to fill in by hand. Rate limited per caller.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ContainerStarterPrompt):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContainerStarterPlan | Error
    """

    return sync_detailed(
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ContainerStarterPrompt,
    org_id: UUID | Unset = UNSET,
) -> Response[ContainerStarterPlan | Error]:
    """Turn one sentence into the editable content of a small website.

     Gated on `hosting.deploy.manage` in the acting organisation (`X-Zinn-Org`). Creates nothing. Picks a
    kind (booking, contact, event, order or waitlist) and fills in short texts with one AI call on the
    organisation's own key or AI credit. `filled_by` says how: `ai`; `no_ai` when there is no key, no
    credit or the account is not in good standing; `unavailable` when the AI provider failed (`failure`
    names the kind of failure); `unreadable` when its answer could not be used. In the last three cases
    the content is an empty form to fill in by hand. Rate limited per caller.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ContainerStarterPrompt):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContainerStarterPlan | Error]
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
    body: ContainerStarterPrompt,
    org_id: UUID | Unset = UNSET,
) -> ContainerStarterPlan | Error | None:
    """Turn one sentence into the editable content of a small website.

     Gated on `hosting.deploy.manage` in the acting organisation (`X-Zinn-Org`). Creates nothing. Picks a
    kind (booking, contact, event, order or waitlist) and fills in short texts with one AI call on the
    organisation's own key or AI credit. `filled_by` says how: `ai`; `no_ai` when there is no key, no
    credit or the account is not in good standing; `unavailable` when the AI provider failed (`failure`
    names the kind of failure); `unreadable` when its answer could not be used. In the last three cases
    the content is an empty form to fill in by hand. Rate limited per caller.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ContainerStarterPrompt):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContainerStarterPlan | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
