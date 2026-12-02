from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.receive_git_hub_projects_webhook_body import ReceiveGitHubProjectsWebhookBody
from ...models.receive_git_hub_projects_webhook_response_202 import ReceiveGitHubProjectsWebhookResponse202
from ...types import Response


def _get_kwargs(
    endpoint_key: str,
    *,
    body: ReceiveGitHubProjectsWebhookBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/board-github/webhook/{endpoint_key}".format(
            endpoint_key=quote(str(endpoint_key), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | ReceiveGitHubProjectsWebhookResponse202 | None:
    if response.status_code == 202:
        response_202 = ReceiveGitHubProjectsWebhookResponse202.from_dict(response.json())

        return response_202

    if response.status_code == 401:
        response_401 = cast(Any, None)
        return response_401

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Any | ReceiveGitHubProjectsWebhookResponse202]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    endpoint_key: str,
    *,
    client: AuthenticatedClient | Client,
    body: ReceiveGitHubProjectsWebhookBody,
) -> Response[Any | ReceiveGitHubProjectsWebhookResponse202]:
    """One GitHub webhook delivery for a linked project.

     **Public and unauthenticated — the HMAC is the authentication.** GitHub cannot present a session, so
    `X-Hub-Signature-256` over the raw body with this connection's own secret is the whole control.

    Answers **202 for every valid delivery, including ones we do not act on** — a ping, or an event type
    we ignore. Answering those with an error paints the endpoint permanently red on the customer's own
    GitHub screen, so a working integration looks broken; the `reason` field says which. A bad or absent
    signature is **401 with an empty body**: a response that distinguished "no such endpoint" from
    "wrong secret" would be an oracle for guessing endpoint keys.

    Args:
        endpoint_key (str):
        body (ReceiveGitHubProjectsWebhookBody): GitHub's own `projects_v2` or `projects_v2_item`
            payload, verbatim.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | ReceiveGitHubProjectsWebhookResponse202]
    """

    kwargs = _get_kwargs(
        endpoint_key=endpoint_key,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    endpoint_key: str,
    *,
    client: AuthenticatedClient | Client,
    body: ReceiveGitHubProjectsWebhookBody,
) -> Any | ReceiveGitHubProjectsWebhookResponse202 | None:
    """One GitHub webhook delivery for a linked project.

     **Public and unauthenticated — the HMAC is the authentication.** GitHub cannot present a session, so
    `X-Hub-Signature-256` over the raw body with this connection's own secret is the whole control.

    Answers **202 for every valid delivery, including ones we do not act on** — a ping, or an event type
    we ignore. Answering those with an error paints the endpoint permanently red on the customer's own
    GitHub screen, so a working integration looks broken; the `reason` field says which. A bad or absent
    signature is **401 with an empty body**: a response that distinguished "no such endpoint" from
    "wrong secret" would be an oracle for guessing endpoint keys.

    Args:
        endpoint_key (str):
        body (ReceiveGitHubProjectsWebhookBody): GitHub's own `projects_v2` or `projects_v2_item`
            payload, verbatim.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | ReceiveGitHubProjectsWebhookResponse202
    """

    return sync_detailed(
        endpoint_key=endpoint_key,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    endpoint_key: str,
    *,
    client: AuthenticatedClient | Client,
    body: ReceiveGitHubProjectsWebhookBody,
) -> Response[Any | ReceiveGitHubProjectsWebhookResponse202]:
    """One GitHub webhook delivery for a linked project.

     **Public and unauthenticated — the HMAC is the authentication.** GitHub cannot present a session, so
    `X-Hub-Signature-256` over the raw body with this connection's own secret is the whole control.

    Answers **202 for every valid delivery, including ones we do not act on** — a ping, or an event type
    we ignore. Answering those with an error paints the endpoint permanently red on the customer's own
    GitHub screen, so a working integration looks broken; the `reason` field says which. A bad or absent
    signature is **401 with an empty body**: a response that distinguished "no such endpoint" from
    "wrong secret" would be an oracle for guessing endpoint keys.

    Args:
        endpoint_key (str):
        body (ReceiveGitHubProjectsWebhookBody): GitHub's own `projects_v2` or `projects_v2_item`
            payload, verbatim.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | ReceiveGitHubProjectsWebhookResponse202]
    """

    kwargs = _get_kwargs(
        endpoint_key=endpoint_key,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    endpoint_key: str,
    *,
    client: AuthenticatedClient | Client,
    body: ReceiveGitHubProjectsWebhookBody,
) -> Any | ReceiveGitHubProjectsWebhookResponse202 | None:
    """One GitHub webhook delivery for a linked project.

     **Public and unauthenticated — the HMAC is the authentication.** GitHub cannot present a session, so
    `X-Hub-Signature-256` over the raw body with this connection's own secret is the whole control.

    Answers **202 for every valid delivery, including ones we do not act on** — a ping, or an event type
    we ignore. Answering those with an error paints the endpoint permanently red on the customer's own
    GitHub screen, so a working integration looks broken; the `reason` field says which. A bad or absent
    signature is **401 with an empty body**: a response that distinguished "no such endpoint" from
    "wrong secret" would be an oracle for guessing endpoint keys.

    Args:
        endpoint_key (str):
        body (ReceiveGitHubProjectsWebhookBody): GitHub's own `projects_v2` or `projects_v2_item`
            payload, verbatim.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | ReceiveGitHubProjectsWebhookResponse202
    """

    return (
        await asyncio_detailed(
            endpoint_key=endpoint_key,
            client=client,
            body=body,
        )
    ).parsed
