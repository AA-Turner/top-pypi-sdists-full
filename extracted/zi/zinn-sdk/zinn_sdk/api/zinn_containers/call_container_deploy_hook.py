from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.container_deploy_hook_call import ContainerDeployHookCall
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    token: str,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/public/deploy-hooks/{token}".format(
            token=quote(str(token), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ContainerDeployHookCall | Error | None:
    if response.status_code == 200:
        response_200 = ContainerDeployHookCall.from_dict(response.json())

        return response_200

    if response.status_code == 202:
        response_202 = ContainerDeployHookCall.from_dict(response.json())

        return response_202

    if response.status_code == 402:
        response_402 = Error.from_dict(response.json())

        return response_402

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ContainerDeployHookCall | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    token: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[ContainerDeployHookCall | Error]:
    """PUBLIC. Rebuild a Zinn® Deploy app from its last git source and deploy it.

     No sign-in: the token in the path is the credential (256 bits; 120 calls an hour per client
    address). No body is needed. Rebuilds from the repository, branch and Dockerfile of the app's last
    build (a private repository through the `zinn-deploy` GitHub App, as a push does) and deploys the
    result. `200` with `started: false`, `reason: already_queued` when a build is already waiting (it
    fetches the newest commit anyway), so a retried call never doubles. The address also works as a push
    webhook of GitLab, Bitbucket, Gitea, Forgejo, Codeberg and Azure DevOps: when their message says
    that another branch was pushed, nothing starts and the answer is `200` with `reason: other_branch`.
    `404` for an unknown or removed token or a deleted app (one answer for all). `409` `NO_GIT_SOURCE`
    when the app has never built from a repository (an uploaded folder has nothing to re-fetch). `402`
    `NOT_PAID` when the plan paying for the app is not paid up.

    Args:
        token (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContainerDeployHookCall | Error]
    """

    kwargs = _get_kwargs(
        token=token,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    token: str,
    *,
    client: AuthenticatedClient | Client,
) -> ContainerDeployHookCall | Error | None:
    """PUBLIC. Rebuild a Zinn® Deploy app from its last git source and deploy it.

     No sign-in: the token in the path is the credential (256 bits; 120 calls an hour per client
    address). No body is needed. Rebuilds from the repository, branch and Dockerfile of the app's last
    build (a private repository through the `zinn-deploy` GitHub App, as a push does) and deploys the
    result. `200` with `started: false`, `reason: already_queued` when a build is already waiting (it
    fetches the newest commit anyway), so a retried call never doubles. The address also works as a push
    webhook of GitLab, Bitbucket, Gitea, Forgejo, Codeberg and Azure DevOps: when their message says
    that another branch was pushed, nothing starts and the answer is `200` with `reason: other_branch`.
    `404` for an unknown or removed token or a deleted app (one answer for all). `409` `NO_GIT_SOURCE`
    when the app has never built from a repository (an uploaded folder has nothing to re-fetch). `402`
    `NOT_PAID` when the plan paying for the app is not paid up.

    Args:
        token (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContainerDeployHookCall | Error
    """

    return sync_detailed(
        token=token,
        client=client,
    ).parsed


async def asyncio_detailed(
    token: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[ContainerDeployHookCall | Error]:
    """PUBLIC. Rebuild a Zinn® Deploy app from its last git source and deploy it.

     No sign-in: the token in the path is the credential (256 bits; 120 calls an hour per client
    address). No body is needed. Rebuilds from the repository, branch and Dockerfile of the app's last
    build (a private repository through the `zinn-deploy` GitHub App, as a push does) and deploys the
    result. `200` with `started: false`, `reason: already_queued` when a build is already waiting (it
    fetches the newest commit anyway), so a retried call never doubles. The address also works as a push
    webhook of GitLab, Bitbucket, Gitea, Forgejo, Codeberg and Azure DevOps: when their message says
    that another branch was pushed, nothing starts and the answer is `200` with `reason: other_branch`.
    `404` for an unknown or removed token or a deleted app (one answer for all). `409` `NO_GIT_SOURCE`
    when the app has never built from a repository (an uploaded folder has nothing to re-fetch). `402`
    `NOT_PAID` when the plan paying for the app is not paid up.

    Args:
        token (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContainerDeployHookCall | Error]
    """

    kwargs = _get_kwargs(
        token=token,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    token: str,
    *,
    client: AuthenticatedClient | Client,
) -> ContainerDeployHookCall | Error | None:
    """PUBLIC. Rebuild a Zinn® Deploy app from its last git source and deploy it.

     No sign-in: the token in the path is the credential (256 bits; 120 calls an hour per client
    address). No body is needed. Rebuilds from the repository, branch and Dockerfile of the app's last
    build (a private repository through the `zinn-deploy` GitHub App, as a push does) and deploys the
    result. `200` with `started: false`, `reason: already_queued` when a build is already waiting (it
    fetches the newest commit anyway), so a retried call never doubles. The address also works as a push
    webhook of GitLab, Bitbucket, Gitea, Forgejo, Codeberg and Azure DevOps: when their message says
    that another branch was pushed, nothing starts and the answer is `200` with `reason: other_branch`.
    `404` for an unknown or removed token or a deleted app (one answer for all). `409` `NO_GIT_SOURCE`
    when the app has never built from a repository (an uploaded folder has nothing to re-fetch). `402`
    `NOT_PAID` when the plan paying for the app is not paid up.

    Args:
        token (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContainerDeployHookCall | Error
    """

    return (
        await asyncio_detailed(
            token=token,
            client=client,
        )
    ).parsed
