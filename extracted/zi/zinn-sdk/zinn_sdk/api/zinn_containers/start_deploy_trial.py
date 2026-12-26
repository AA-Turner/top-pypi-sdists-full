from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.deploy_trial_started import DeployTrialStarted
from ...models.error import Error
from ...models.start_deploy_trial_body import StartDeployTrialBody
from ...types import Response


def _get_kwargs(
    *,
    body: StartDeployTrialBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/public/deploy/trial",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> DeployTrialStarted | Error | None:
    if response.status_code == 201:
        response_201 = DeployTrialStarted.from_dict(response.json())

        return response_201

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())

        return response_400

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[DeployTrialStarted | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: StartDeployTrialBody,
) -> Response[DeployTrialStarted | Error]:
    """Deploy a public Git repository with no account, live for 24 hours.

     `npx @zinn-digital/zinn deploy` with no key calls this. Builds the repository with `zinn:auto` on
    the free plan in Zinn® Deploy's house trial organisation and answers with the app's live address and
    a claim token, shown ONCE (only its hash is kept). Open the `claim_url` signed in to keep the app in
    your own organisation; an unclaimed trial is deleted when it expires. Anonymous and bounded: 3
    trials per client address per day, a total cap on live trials, the free plan's own limits and the
    abuse scan. Refused while trials are switched off.

    Args:
        body (StartDeployTrialBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DeployTrialStarted | Error]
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
    body: StartDeployTrialBody,
) -> DeployTrialStarted | Error | None:
    """Deploy a public Git repository with no account, live for 24 hours.

     `npx @zinn-digital/zinn deploy` with no key calls this. Builds the repository with `zinn:auto` on
    the free plan in Zinn® Deploy's house trial organisation and answers with the app's live address and
    a claim token, shown ONCE (only its hash is kept). Open the `claim_url` signed in to keep the app in
    your own organisation; an unclaimed trial is deleted when it expires. Anonymous and bounded: 3
    trials per client address per day, a total cap on live trials, the free plan's own limits and the
    abuse scan. Refused while trials are switched off.

    Args:
        body (StartDeployTrialBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DeployTrialStarted | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: StartDeployTrialBody,
) -> Response[DeployTrialStarted | Error]:
    """Deploy a public Git repository with no account, live for 24 hours.

     `npx @zinn-digital/zinn deploy` with no key calls this. Builds the repository with `zinn:auto` on
    the free plan in Zinn® Deploy's house trial organisation and answers with the app's live address and
    a claim token, shown ONCE (only its hash is kept). Open the `claim_url` signed in to keep the app in
    your own organisation; an unclaimed trial is deleted when it expires. Anonymous and bounded: 3
    trials per client address per day, a total cap on live trials, the free plan's own limits and the
    abuse scan. Refused while trials are switched off.

    Args:
        body (StartDeployTrialBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DeployTrialStarted | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: StartDeployTrialBody,
) -> DeployTrialStarted | Error | None:
    """Deploy a public Git repository with no account, live for 24 hours.

     `npx @zinn-digital/zinn deploy` with no key calls this. Builds the repository with `zinn:auto` on
    the free plan in Zinn® Deploy's house trial organisation and answers with the app's live address and
    a claim token, shown ONCE (only its hash is kept). Open the `claim_url` signed in to keep the app in
    your own organisation; an unclaimed trial is deleted when it expires. Anonymous and bounded: 3
    trials per client address per day, a total cap on live trials, the free plan's own limits and the
    abuse scan. Refused while trials are switched off.

    Args:
        body (StartDeployTrialBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DeployTrialStarted | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
