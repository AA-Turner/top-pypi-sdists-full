from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.seo_autopilot_trial_offer import SeoAutopilotTrialOffer
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/seo-autopilot/trial",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SeoAutopilotTrialOffer | None:
    if response.status_code == 200:
        response_200 = SeoAutopilotTrialOffer.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SeoAutopilotTrialOffer]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SeoAutopilotTrialOffer]:
    """Whether the organisation may start the AI Visibility Essentials free trial.

     TRIALGAPS (owner 2026-12-13): the 7-day card-free trial of AI Visibility Essentials (never SEO
    services, never a higher tier). `available` is false while the tier is held from sale; `eligible` is
    false once the organisation had the trial or already has a paid plan, and `refusal` names why. Reads
    only.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoAutopilotTrialOffer]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | SeoAutopilotTrialOffer | None:
    """Whether the organisation may start the AI Visibility Essentials free trial.

     TRIALGAPS (owner 2026-12-13): the 7-day card-free trial of AI Visibility Essentials (never SEO
    services, never a higher tier). `available` is false while the tier is held from sale; `eligible` is
    false once the organisation had the trial or already has a paid plan, and `refusal` names why. Reads
    only.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoAutopilotTrialOffer
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SeoAutopilotTrialOffer]:
    """Whether the organisation may start the AI Visibility Essentials free trial.

     TRIALGAPS (owner 2026-12-13): the 7-day card-free trial of AI Visibility Essentials (never SEO
    services, never a higher tier). `available` is false while the tier is held from sale; `eligible` is
    false once the organisation had the trial or already has a paid plan, and `refusal` names why. Reads
    only.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoAutopilotTrialOffer]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | SeoAutopilotTrialOffer | None:
    """Whether the organisation may start the AI Visibility Essentials free trial.

     TRIALGAPS (owner 2026-12-13): the 7-day card-free trial of AI Visibility Essentials (never SEO
    services, never a higher tier). `available` is false while the tier is held from sale; `eligible` is
    false once the organisation had the trial or already has a paid plan, and `refusal` names why. Reads
    only.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoAutopilotTrialOffer
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
