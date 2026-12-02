from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_brief import AdsBrief
from ...models.error import Error
from ...models.set_ads_brief_body import SetAdsBriefBody
from ...types import Response


def _get_kwargs(
    *,
    body: SetAdsBriefBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/ads/brief",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AdsBrief | Error | None:
    if response.status_code == 200:
        response_200 = AdsBrief.from_dict(response.json())

        return response_200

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[AdsBrief | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SetAdsBriefBody,
) -> Response[AdsBrief | Error]:
    """State the objective and the budget once, for every network.

     Gated on `ads.manage`; audit action `ads.brief_set`. Sets the cross-network monthly ceiling to
    `budget_minor` and ranks the split by `objective`; the brief it replaces is kept 30 days for
    `undoAdsBrief`. Measured again now by a Temporal workflow, never in the request; nothing is applied
    (approve-first unless `mode: auto`). Refusals `refusal.adsconnect.briefBadObjective`,
    `briefBadBudget`, `briefBadCurrency`, `briefBadTarget`, `briefBadTestShare`, `briefBadMode`.

    Args:
        body (SetAdsBriefBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsBrief | Error]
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
    body: SetAdsBriefBody,
) -> AdsBrief | Error | None:
    """State the objective and the budget once, for every network.

     Gated on `ads.manage`; audit action `ads.brief_set`. Sets the cross-network monthly ceiling to
    `budget_minor` and ranks the split by `objective`; the brief it replaces is kept 30 days for
    `undoAdsBrief`. Measured again now by a Temporal workflow, never in the request; nothing is applied
    (approve-first unless `mode: auto`). Refusals `refusal.adsconnect.briefBadObjective`,
    `briefBadBudget`, `briefBadCurrency`, `briefBadTarget`, `briefBadTestShare`, `briefBadMode`.

    Args:
        body (SetAdsBriefBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsBrief | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SetAdsBriefBody,
) -> Response[AdsBrief | Error]:
    """State the objective and the budget once, for every network.

     Gated on `ads.manage`; audit action `ads.brief_set`. Sets the cross-network monthly ceiling to
    `budget_minor` and ranks the split by `objective`; the brief it replaces is kept 30 days for
    `undoAdsBrief`. Measured again now by a Temporal workflow, never in the request; nothing is applied
    (approve-first unless `mode: auto`). Refusals `refusal.adsconnect.briefBadObjective`,
    `briefBadBudget`, `briefBadCurrency`, `briefBadTarget`, `briefBadTestShare`, `briefBadMode`.

    Args:
        body (SetAdsBriefBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsBrief | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: SetAdsBriefBody,
) -> AdsBrief | Error | None:
    """State the objective and the budget once, for every network.

     Gated on `ads.manage`; audit action `ads.brief_set`. Sets the cross-network monthly ceiling to
    `budget_minor` and ranks the split by `objective`; the brief it replaces is kept 30 days for
    `undoAdsBrief`. Measured again now by a Temporal workflow, never in the request; nothing is applied
    (approve-first unless `mode: auto`). Refusals `refusal.adsconnect.briefBadObjective`,
    `briefBadBudget`, `briefBadCurrency`, `briefBadTarget`, `briefBadTestShare`, `briefBadMode`.

    Args:
        body (SetAdsBriefBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsBrief | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
