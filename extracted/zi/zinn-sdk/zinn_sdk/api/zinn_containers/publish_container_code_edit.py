from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.publish_container_code_edit_body import PublishContainerCodeEditBody
from ...models.publish_container_code_edit_response_202 import PublishContainerCodeEditResponse202
from ...types import Response


def _get_kwargs(
    app_id: UUID,
    *,
    body: PublishContainerCodeEditBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/containers/{app_id}/code/publish".format(
            app_id=quote(str(app_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PublishContainerCodeEditResponse202 | None:
    if response.status_code == 202:
        response_202 = PublishContainerCodeEditResponse202.from_dict(response.json())

        return response_202

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | PublishContainerCodeEditResponse202]:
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
    body: PublishContainerCodeEditBody,
) -> Response[Error | PublishContainerCodeEditResponse202]:
    """Commit an edit to the app's Git branch and rebuild, so nothing is lost on redeploy.

     Gated on `hosting.deploy.manage`. Reads the GitHub repository and branch of the app's latest build
    with the org's Zinn® Deploy GitHub App installation (or stored token); the token is never returned.
    409 `NO_REPO`: the app was not built from GitHub; 409 `STARTER_TEMPLATE`: the app runs one of our
    public starter templates (an offer to fork it, shown as info); 409 `NO_CONNECTION`: the org's
    connection holds no token for the repository (it may not be the customer's, e.g. our Node starter;
    the refusal names the fork path); 409 `NO_ACCESS`: GitHub refused the token. One commit to the app's
    branch carrying `sha`; GitHub refuses a stale `sha` and this answers 409 `CONFLICT` with nothing
    saved. A build of the branch is then queued (or the one already queued is named). Audit-logged with
    the path and commit, never the content.

    Args:
        app_id (UUID):
        body (PublishContainerCodeEditBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PublishContainerCodeEditResponse202]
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
    body: PublishContainerCodeEditBody,
) -> Error | PublishContainerCodeEditResponse202 | None:
    """Commit an edit to the app's Git branch and rebuild, so nothing is lost on redeploy.

     Gated on `hosting.deploy.manage`. Reads the GitHub repository and branch of the app's latest build
    with the org's Zinn® Deploy GitHub App installation (or stored token); the token is never returned.
    409 `NO_REPO`: the app was not built from GitHub; 409 `STARTER_TEMPLATE`: the app runs one of our
    public starter templates (an offer to fork it, shown as info); 409 `NO_CONNECTION`: the org's
    connection holds no token for the repository (it may not be the customer's, e.g. our Node starter;
    the refusal names the fork path); 409 `NO_ACCESS`: GitHub refused the token. One commit to the app's
    branch carrying `sha`; GitHub refuses a stale `sha` and this answers 409 `CONFLICT` with nothing
    saved. A build of the branch is then queued (or the one already queued is named). Audit-logged with
    the path and commit, never the content.

    Args:
        app_id (UUID):
        body (PublishContainerCodeEditBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PublishContainerCodeEditResponse202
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
    body: PublishContainerCodeEditBody,
) -> Response[Error | PublishContainerCodeEditResponse202]:
    """Commit an edit to the app's Git branch and rebuild, so nothing is lost on redeploy.

     Gated on `hosting.deploy.manage`. Reads the GitHub repository and branch of the app's latest build
    with the org's Zinn® Deploy GitHub App installation (or stored token); the token is never returned.
    409 `NO_REPO`: the app was not built from GitHub; 409 `STARTER_TEMPLATE`: the app runs one of our
    public starter templates (an offer to fork it, shown as info); 409 `NO_CONNECTION`: the org's
    connection holds no token for the repository (it may not be the customer's, e.g. our Node starter;
    the refusal names the fork path); 409 `NO_ACCESS`: GitHub refused the token. One commit to the app's
    branch carrying `sha`; GitHub refuses a stale `sha` and this answers 409 `CONFLICT` with nothing
    saved. A build of the branch is then queued (or the one already queued is named). Audit-logged with
    the path and commit, never the content.

    Args:
        app_id (UUID):
        body (PublishContainerCodeEditBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PublishContainerCodeEditResponse202]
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
    body: PublishContainerCodeEditBody,
) -> Error | PublishContainerCodeEditResponse202 | None:
    """Commit an edit to the app's Git branch and rebuild, so nothing is lost on redeploy.

     Gated on `hosting.deploy.manage`. Reads the GitHub repository and branch of the app's latest build
    with the org's Zinn® Deploy GitHub App installation (or stored token); the token is never returned.
    409 `NO_REPO`: the app was not built from GitHub; 409 `STARTER_TEMPLATE`: the app runs one of our
    public starter templates (an offer to fork it, shown as info); 409 `NO_CONNECTION`: the org's
    connection holds no token for the repository (it may not be the customer's, e.g. our Node starter;
    the refusal names the fork path); 409 `NO_ACCESS`: GitHub refused the token. One commit to the app's
    branch carrying `sha`; GitHub refuses a stale `sha` and this answers 409 `CONFLICT` with nothing
    saved. A build of the branch is then queued (or the one already queued is named). Audit-logged with
    the path and commit, never the content.

    Args:
        app_id (UUID):
        body (PublishContainerCodeEditBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PublishContainerCodeEditResponse202
    """

    return (
        await asyncio_detailed(
            app_id=app_id,
            client=client,
            body=body,
        )
    ).parsed
