from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.connect_container_campaigns_body import ConnectContainerCampaignsBody
from ...models.container_campaigns_addon import ContainerCampaignsAddon
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    app_id: UUID,
    *,
    body: ConnectContainerCampaignsBody | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/containers/{app_id}/addons/campaigns".format(
            app_id=quote(str(app_id), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ContainerCampaignsAddon | Error | None:
    if response.status_code == 200:
        response_200 = ContainerCampaignsAddon.from_dict(response.json())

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

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ContainerCampaignsAddon | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ConnectContainerCampaignsBody | Unset = UNSET,
) -> Response[ContainerCampaignsAddon | Error]:
    """Connect an app to Zinn® Campaigns.

     Gated on `hosting.deploy.manage` and `email_marketing.manage`. Adds one script line to the app's own
    code (a commit to the branch it is built from, or a new copy of the uploaded folder), sets
    `ZINN_CAMPAIGNS_URL` and the secret `ZINN_CAMPAIGNS_KEY`, makes a list with a sign-up form for the
    app's leads, and builds the app again. Idempotent: a second call changes nothing, and it puts the
    line back when a newer upload does not have it. When the code cannot be changed, the app is
    connected all the same, `reason` says why and `snippet_html` is the line to paste by hand. The
    secret is never in an answer.

    Args:
        app_id (UUID):
        body (ConnectContainerCampaignsBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContainerCampaignsAddon | Error]
    """

    kwargs = _get_kwargs(
        app_id=app_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ConnectContainerCampaignsBody | Unset = UNSET,
) -> ContainerCampaignsAddon | Error | None:
    """Connect an app to Zinn® Campaigns.

     Gated on `hosting.deploy.manage` and `email_marketing.manage`. Adds one script line to the app's own
    code (a commit to the branch it is built from, or a new copy of the uploaded folder), sets
    `ZINN_CAMPAIGNS_URL` and the secret `ZINN_CAMPAIGNS_KEY`, makes a list with a sign-up form for the
    app's leads, and builds the app again. Idempotent: a second call changes nothing, and it puts the
    line back when a newer upload does not have it. When the code cannot be changed, the app is
    connected all the same, `reason` says why and `snippet_html` is the line to paste by hand. The
    secret is never in an answer.

    Args:
        app_id (UUID):
        body (ConnectContainerCampaignsBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContainerCampaignsAddon | Error
    """

    return sync_detailed(
        app_id=app_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ConnectContainerCampaignsBody | Unset = UNSET,
) -> Response[ContainerCampaignsAddon | Error]:
    """Connect an app to Zinn® Campaigns.

     Gated on `hosting.deploy.manage` and `email_marketing.manage`. Adds one script line to the app's own
    code (a commit to the branch it is built from, or a new copy of the uploaded folder), sets
    `ZINN_CAMPAIGNS_URL` and the secret `ZINN_CAMPAIGNS_KEY`, makes a list with a sign-up form for the
    app's leads, and builds the app again. Idempotent: a second call changes nothing, and it puts the
    line back when a newer upload does not have it. When the code cannot be changed, the app is
    connected all the same, `reason` says why and `snippet_html` is the line to paste by hand. The
    secret is never in an answer.

    Args:
        app_id (UUID):
        body (ConnectContainerCampaignsBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContainerCampaignsAddon | Error]
    """

    kwargs = _get_kwargs(
        app_id=app_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ConnectContainerCampaignsBody | Unset = UNSET,
) -> ContainerCampaignsAddon | Error | None:
    """Connect an app to Zinn® Campaigns.

     Gated on `hosting.deploy.manage` and `email_marketing.manage`. Adds one script line to the app's own
    code (a commit to the branch it is built from, or a new copy of the uploaded folder), sets
    `ZINN_CAMPAIGNS_URL` and the secret `ZINN_CAMPAIGNS_KEY`, makes a list with a sign-up form for the
    app's leads, and builds the app again. Idempotent: a second call changes nothing, and it puts the
    line back when a newer upload does not have it. When the code cannot be changed, the app is
    connected all the same, `reason` says why and `snippet_html` is the line to paste by hand. The
    secret is never in an answer.

    Args:
        app_id (UUID):
        body (ConnectContainerCampaignsBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContainerCampaignsAddon | Error
    """

    return (
        await asyncio_detailed(
            app_id=app_id,
            client=client,
            body=body,
        )
    ).parsed
