from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_cross_budget import AdsCrossBudget
from ...models.error import Error
from ...models.undo_ads_cross_budget_body import UndoAdsCrossBudgetBody
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: UndoAdsCrossBudgetBody | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/cross-budget/undo",
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AdsCrossBudget | Error | None:
    if response.status_code == 200:
        response_200 = AdsCrossBudget.from_dict(response.json())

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


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AdsCrossBudget | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: UndoAdsCrossBudgetBody | Unset = UNSET,
) -> Response[AdsCrossBudget | Error]:
    """Put back the monthly ceilings from before the last apply.

     Gated on `ads.manage`; audit action `ads.cross_budget_undo`. Refused with
    `refusal.adsconnect.crossNothingToUndo` when the last apply was already undone.

    Args:
        body (UndoAdsCrossBudgetBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsCrossBudget | Error]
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
    body: UndoAdsCrossBudgetBody | Unset = UNSET,
) -> AdsCrossBudget | Error | None:
    """Put back the monthly ceilings from before the last apply.

     Gated on `ads.manage`; audit action `ads.cross_budget_undo`. Refused with
    `refusal.adsconnect.crossNothingToUndo` when the last apply was already undone.

    Args:
        body (UndoAdsCrossBudgetBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsCrossBudget | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: UndoAdsCrossBudgetBody | Unset = UNSET,
) -> Response[AdsCrossBudget | Error]:
    """Put back the monthly ceilings from before the last apply.

     Gated on `ads.manage`; audit action `ads.cross_budget_undo`. Refused with
    `refusal.adsconnect.crossNothingToUndo` when the last apply was already undone.

    Args:
        body (UndoAdsCrossBudgetBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsCrossBudget | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: UndoAdsCrossBudgetBody | Unset = UNSET,
) -> AdsCrossBudget | Error | None:
    """Put back the monthly ceilings from before the last apply.

     Gated on `ads.manage`; audit action `ads.cross_budget_undo`. Refused with
    `refusal.adsconnect.crossNothingToUndo` when the last apply was already undone.

    Args:
        body (UndoAdsCrossBudgetBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsCrossBudget | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
