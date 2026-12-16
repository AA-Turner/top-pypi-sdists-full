from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.create_social_approval_link_body import CreateSocialApprovalLinkBody
from ...models.error import Error
from ...models.social_approval_link import SocialApprovalLink
from ...types import Response


def _get_kwargs(
    *,
    body: CreateSocialApprovalLinkBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/social/approval-links",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SocialApprovalLink | None:
    if response.status_code == 201:
        response_201 = SocialApprovalLink.from_dict(response.json())

        return response_201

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
) -> Response[Error | SocialApprovalLink]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: CreateSocialApprovalLinkBody,
) -> Response[Error | SocialApprovalLink]:
    """Make a no-login client approval link (1 to 30 days). The URL is shown ONCE.

     Only the token's SHA-256 is stored. The link opens the organisation's waiting posts and
    nothing else; the client approves, rejects (with a reason) or comments, giving a name.
    `label` is a private note for the team, never shown to the client. Audit-logged.

    Args:
        body (CreateSocialApprovalLinkBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SocialApprovalLink]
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
    body: CreateSocialApprovalLinkBody,
) -> Error | SocialApprovalLink | None:
    """Make a no-login client approval link (1 to 30 days). The URL is shown ONCE.

     Only the token's SHA-256 is stored. The link opens the organisation's waiting posts and
    nothing else; the client approves, rejects (with a reason) or comments, giving a name.
    `label` is a private note for the team, never shown to the client. Audit-logged.

    Args:
        body (CreateSocialApprovalLinkBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SocialApprovalLink
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: CreateSocialApprovalLinkBody,
) -> Response[Error | SocialApprovalLink]:
    """Make a no-login client approval link (1 to 30 days). The URL is shown ONCE.

     Only the token's SHA-256 is stored. The link opens the organisation's waiting posts and
    nothing else; the client approves, rejects (with a reason) or comments, giving a name.
    `label` is a private note for the team, never shown to the client. Audit-logged.

    Args:
        body (CreateSocialApprovalLinkBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SocialApprovalLink]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: CreateSocialApprovalLinkBody,
) -> Error | SocialApprovalLink | None:
    """Make a no-login client approval link (1 to 30 days). The URL is shown ONCE.

     Only the token's SHA-256 is stored. The link opens the organisation's waiting posts and
    nothing else; the client approves, rejects (with a reason) or comments, giving a name.
    `label` is a private note for the team, never shown to the client. Audit-logged.

    Args:
        body (CreateSocialApprovalLinkBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SocialApprovalLink
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
