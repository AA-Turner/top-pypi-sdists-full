from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.syndication_plan import SyndicationPlan
from ...models.syndication_plan_write import SyndicationPlanWrite
from ...types import Response


def _get_kwargs(
    plan_id: UUID,
    *,
    body: SyndicationPlanWrite,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/syndication/plans/{plan_id}".format(
            plan_id=quote(str(plan_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SyndicationPlan | None:
    if response.status_code == 200:
        response_200 = SyndicationPlan.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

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
) -> Response[Error | SyndicationPlan]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    plan_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SyndicationPlanWrite,
) -> Response[Error | SyndicationPlan]:
    """Change a plan's channels or behaviour.

     Replaces the plan's channel set with `connection_ids`. ⛔ Each id is re-checked against the CALLER's
    scope, not merely the plan's org — a connection id is a UUID somebody could paste, and a plan naming
    another tenant's connection would post this article to that tenant's account. Gated on
    `syndication.manage`.

    Args:
        plan_id (UUID):
        body (SyndicationPlanWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SyndicationPlan]
    """

    kwargs = _get_kwargs(
        plan_id=plan_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    plan_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SyndicationPlanWrite,
) -> Error | SyndicationPlan | None:
    """Change a plan's channels or behaviour.

     Replaces the plan's channel set with `connection_ids`. ⛔ Each id is re-checked against the CALLER's
    scope, not merely the plan's org — a connection id is a UUID somebody could paste, and a plan naming
    another tenant's connection would post this article to that tenant's account. Gated on
    `syndication.manage`.

    Args:
        plan_id (UUID):
        body (SyndicationPlanWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SyndicationPlan
    """

    return sync_detailed(
        plan_id=plan_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    plan_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SyndicationPlanWrite,
) -> Response[Error | SyndicationPlan]:
    """Change a plan's channels or behaviour.

     Replaces the plan's channel set with `connection_ids`. ⛔ Each id is re-checked against the CALLER's
    scope, not merely the plan's org — a connection id is a UUID somebody could paste, and a plan naming
    another tenant's connection would post this article to that tenant's account. Gated on
    `syndication.manage`.

    Args:
        plan_id (UUID):
        body (SyndicationPlanWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SyndicationPlan]
    """

    kwargs = _get_kwargs(
        plan_id=plan_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    plan_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SyndicationPlanWrite,
) -> Error | SyndicationPlan | None:
    """Change a plan's channels or behaviour.

     Replaces the plan's channel set with `connection_ids`. ⛔ Each id is re-checked against the CALLER's
    scope, not merely the plan's org — a connection id is a UUID somebody could paste, and a plan naming
    another tenant's connection would post this article to that tenant's account. Gated on
    `syndication.manage`.

    Args:
        plan_id (UUID):
        body (SyndicationPlanWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SyndicationPlan
    """

    return (
        await asyncio_detailed(
            plan_id=plan_id,
            client=client,
            body=body,
        )
    ).parsed
