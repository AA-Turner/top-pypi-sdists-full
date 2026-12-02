from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.git_hub_webhook_setup import GitHubWebhookSetup
from ...types import Response


def _get_kwargs(
    link_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/board-github/links/{link_id}/webhook".format(
            link_id=quote(str(link_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GitHubWebhookSetup | None:
    if response.status_code == 200:
        response_200 = GitHubWebhookSetup.from_dict(response.json())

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

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | GitHubWebhookSetup]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    link_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | GitHubWebhookSetup]:
    """Try again to create the webhook on GitHub, and mint a fresh secret.

     For the customer who has just granted the permission that was missing, and for rotating a secret
    that has been shown to somebody it should not have been. **The secret changes on every call**, so a
    hook the customer created by hand stops verifying until they paste the new one — which is why the
    response says which state resulted.

    Args:
        link_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GitHubWebhookSetup]
    """

    kwargs = _get_kwargs(
        link_id=link_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    link_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | GitHubWebhookSetup | None:
    """Try again to create the webhook on GitHub, and mint a fresh secret.

     For the customer who has just granted the permission that was missing, and for rotating a secret
    that has been shown to somebody it should not have been. **The secret changes on every call**, so a
    hook the customer created by hand stops verifying until they paste the new one — which is why the
    response says which state resulted.

    Args:
        link_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GitHubWebhookSetup
    """

    return sync_detailed(
        link_id=link_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    link_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | GitHubWebhookSetup]:
    """Try again to create the webhook on GitHub, and mint a fresh secret.

     For the customer who has just granted the permission that was missing, and for rotating a secret
    that has been shown to somebody it should not have been. **The secret changes on every call**, so a
    hook the customer created by hand stops verifying until they paste the new one — which is why the
    response says which state resulted.

    Args:
        link_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GitHubWebhookSetup]
    """

    kwargs = _get_kwargs(
        link_id=link_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    link_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | GitHubWebhookSetup | None:
    """Try again to create the webhook on GitHub, and mint a fresh secret.

     For the customer who has just granted the permission that was missing, and for rotating a secret
    that has been shown to somebody it should not have been. **The secret changes on every call**, so a
    hook the customer created by hand stops verifying until they paste the new one — which is why the
    response says which state resulted.

    Args:
        link_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GitHubWebhookSetup
    """

    return (
        await asyncio_detailed(
            link_id=link_id,
            client=client,
        )
    ).parsed
