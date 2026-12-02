from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.receive_git_push_webhook_body import ReceiveGitPushWebhookBody
from ...models.receive_git_push_webhook_provider import ReceiveGitPushWebhookProvider
from ...models.webhook_ack import WebhookAck
from ...types import Response


def _get_kwargs(
    provider: ReceiveGitPushWebhookProvider,
    repo_id: UUID,
    *,
    body: ReceiveGitPushWebhookBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/webhooks/git/{provider}/{repo_id}".format(
            provider=quote(str(provider), safe=""),
            repo_id=quote(str(repo_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | WebhookAck | None:
    if response.status_code == 200:
        response_200 = WebhookAck.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())

        return response_400

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | WebhookAck]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    provider: ReceiveGitPushWebhookProvider,
    repo_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ReceiveGitPushWebhookBody,
) -> Response[Error | WebhookAck]:
    """Ingest a push from a customer's git provider and deploy it.

     **Unauthenticated by design** — the git provider holds no Zinn® credential, so the signature over
    the raw body *is* the authentication. A verified push on the branch a repository is wired to
    triggers a deploy of that site.

    ⛔ The `repoId` in the path identifies which connection's secret verifies the signature; it is not a
    permission. A request whose signature does not verify is refused before anything is read from it.

    Args:
        provider (ReceiveGitPushWebhookProvider):
        repo_id (UUID):
        body (ReceiveGitPushWebhookBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | WebhookAck]
    """

    kwargs = _get_kwargs(
        provider=provider,
        repo_id=repo_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    provider: ReceiveGitPushWebhookProvider,
    repo_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ReceiveGitPushWebhookBody,
) -> Error | WebhookAck | None:
    """Ingest a push from a customer's git provider and deploy it.

     **Unauthenticated by design** — the git provider holds no Zinn® credential, so the signature over
    the raw body *is* the authentication. A verified push on the branch a repository is wired to
    triggers a deploy of that site.

    ⛔ The `repoId` in the path identifies which connection's secret verifies the signature; it is not a
    permission. A request whose signature does not verify is refused before anything is read from it.

    Args:
        provider (ReceiveGitPushWebhookProvider):
        repo_id (UUID):
        body (ReceiveGitPushWebhookBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | WebhookAck
    """

    return sync_detailed(
        provider=provider,
        repo_id=repo_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    provider: ReceiveGitPushWebhookProvider,
    repo_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ReceiveGitPushWebhookBody,
) -> Response[Error | WebhookAck]:
    """Ingest a push from a customer's git provider and deploy it.

     **Unauthenticated by design** — the git provider holds no Zinn® credential, so the signature over
    the raw body *is* the authentication. A verified push on the branch a repository is wired to
    triggers a deploy of that site.

    ⛔ The `repoId` in the path identifies which connection's secret verifies the signature; it is not a
    permission. A request whose signature does not verify is refused before anything is read from it.

    Args:
        provider (ReceiveGitPushWebhookProvider):
        repo_id (UUID):
        body (ReceiveGitPushWebhookBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | WebhookAck]
    """

    kwargs = _get_kwargs(
        provider=provider,
        repo_id=repo_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    provider: ReceiveGitPushWebhookProvider,
    repo_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ReceiveGitPushWebhookBody,
) -> Error | WebhookAck | None:
    """Ingest a push from a customer's git provider and deploy it.

     **Unauthenticated by design** — the git provider holds no Zinn® credential, so the signature over
    the raw body *is* the authentication. A verified push on the branch a repository is wired to
    triggers a deploy of that site.

    ⛔ The `repoId` in the path identifies which connection's secret verifies the signature; it is not a
    permission. A request whose signature does not verify is refused before anything is read from it.

    Args:
        provider (ReceiveGitPushWebhookProvider):
        repo_id (UUID):
        body (ReceiveGitPushWebhookBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | WebhookAck
    """

    return (
        await asyncio_detailed(
            provider=provider,
            repo_id=repo_id,
            client=client,
            body=body,
        )
    ).parsed
