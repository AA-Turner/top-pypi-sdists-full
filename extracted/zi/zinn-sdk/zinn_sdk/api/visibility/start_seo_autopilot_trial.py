from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.start_seo_autopilot_trial_response_201 import StartSeoAutopilotTrialResponse201
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/seo-autopilot/trial",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | StartSeoAutopilotTrialResponse201 | None:
    if response.status_code == 201:
        response_201 = StartSeoAutopilotTrialResponse201.from_dict(response.json())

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

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | StartSeoAutopilotTrialResponse201]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | StartSeoAutopilotTrialResponse201]:
    """Start the AI Visibility Essentials 7-day free trial.

     Grants AI Visibility Essentials free for 7 days (1 brand, 25 AI questions a week, 3 engines, 5 new
    listings), no card. It stops granting at the end; nothing is charged. `404` while the tier is held
    from sale; `409` when the organisation already had the trial or already has a paid plan. Audit-
    logged.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StartSeoAutopilotTrialResponse201]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | StartSeoAutopilotTrialResponse201 | None:
    """Start the AI Visibility Essentials 7-day free trial.

     Grants AI Visibility Essentials free for 7 days (1 brand, 25 AI questions a week, 3 engines, 5 new
    listings), no card. It stops granting at the end; nothing is charged. `404` while the tier is held
    from sale; `409` when the organisation already had the trial or already has a paid plan. Audit-
    logged.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StartSeoAutopilotTrialResponse201
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | StartSeoAutopilotTrialResponse201]:
    """Start the AI Visibility Essentials 7-day free trial.

     Grants AI Visibility Essentials free for 7 days (1 brand, 25 AI questions a week, 3 engines, 5 new
    listings), no card. It stops granting at the end; nothing is charged. `404` while the tier is held
    from sale; `409` when the organisation already had the trial or already has a paid plan. Audit-
    logged.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StartSeoAutopilotTrialResponse201]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | StartSeoAutopilotTrialResponse201 | None:
    """Start the AI Visibility Essentials 7-day free trial.

     Grants AI Visibility Essentials free for 7 days (1 brand, 25 AI questions a week, 3 engines, 5 new
    listings), no card. It stops granting at the end; nothing is charged. `404` while the tier is held
    from sale; `409` when the organisation already had the trial or already has a paid plan. Audit-
    logged.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StartSeoAutopilotTrialResponse201
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
