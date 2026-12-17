from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.seo_tools_trial_offer import SeoToolsTrialOffer
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/seo-tools/trial",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SeoToolsTrialOffer | None:
    if response.status_code == 200:
        response_200 = SeoToolsTrialOffer.from_dict(response.json())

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
) -> Response[Error | SeoToolsTrialOffer]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SeoToolsTrialOffer]:
    """Whether the organisation may start the SEO tools free trial.

     TRIALAUDIT (owner 2026-12-15): the 7-day card-free trial of the SEO tools, the Starter plan of every
    tool except AI Visibility (which has its own trial). `available` is false when no tool is on sale;
    `eligible` is false once the organisation had the trial or already has an SEO tool, and `refusal`
    names why. Reads only.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoToolsTrialOffer]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | SeoToolsTrialOffer | None:
    """Whether the organisation may start the SEO tools free trial.

     TRIALAUDIT (owner 2026-12-15): the 7-day card-free trial of the SEO tools, the Starter plan of every
    tool except AI Visibility (which has its own trial). `available` is false when no tool is on sale;
    `eligible` is false once the organisation had the trial or already has an SEO tool, and `refusal`
    names why. Reads only.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoToolsTrialOffer
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SeoToolsTrialOffer]:
    """Whether the organisation may start the SEO tools free trial.

     TRIALAUDIT (owner 2026-12-15): the 7-day card-free trial of the SEO tools, the Starter plan of every
    tool except AI Visibility (which has its own trial). `available` is false when no tool is on sale;
    `eligible` is false once the organisation had the trial or already has an SEO tool, and `refusal`
    names why. Reads only.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoToolsTrialOffer]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | SeoToolsTrialOffer | None:
    """Whether the organisation may start the SEO tools free trial.

     TRIALAUDIT (owner 2026-12-15): the 7-day card-free trial of the SEO tools, the Starter plan of every
    tool except AI Visibility (which has its own trial). `available` is false when no tool is on sale;
    `eligible` is false once the organisation had the trial or already has an SEO tool, and `refusal`
    names why. Reads only.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoToolsTrialOffer
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
