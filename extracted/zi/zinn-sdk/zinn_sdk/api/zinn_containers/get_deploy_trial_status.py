from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.deploy_trial_status import DeployTrialStatus
from ...models.deploy_trial_token import DeployTrialToken
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: DeployTrialToken,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/public/deploy/trial/status",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> DeployTrialStatus | Error | None:
    if response.status_code == 200:
        response_200 = DeployTrialStatus.from_dict(response.json())

        return response_200

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[DeployTrialStatus | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: DeployTrialToken,
) -> Response[DeployTrialStatus | Error]:
    """A trial app's address, state and expiry, by its claim token.

     The token travels in the body, never in a URL a log would keep. 404 once the trial is claimed,
    deleted or expired.

    Args:
        body (DeployTrialToken):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DeployTrialStatus | Error]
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
    body: DeployTrialToken,
) -> DeployTrialStatus | Error | None:
    """A trial app's address, state and expiry, by its claim token.

     The token travels in the body, never in a URL a log would keep. 404 once the trial is claimed,
    deleted or expired.

    Args:
        body (DeployTrialToken):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DeployTrialStatus | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: DeployTrialToken,
) -> Response[DeployTrialStatus | Error]:
    """A trial app's address, state and expiry, by its claim token.

     The token travels in the body, never in a URL a log would keep. 404 once the trial is claimed,
    deleted or expired.

    Args:
        body (DeployTrialToken):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DeployTrialStatus | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: DeployTrialToken,
) -> DeployTrialStatus | Error | None:
    """A trial app's address, state and expiry, by its claim token.

     The token travels in the body, never in a URL a log would keep. 404 once the trial is claimed,
    deleted or expired.

    Args:
        body (DeployTrialToken):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DeployTrialStatus | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
