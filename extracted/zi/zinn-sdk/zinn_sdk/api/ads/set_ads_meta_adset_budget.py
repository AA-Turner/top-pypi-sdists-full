from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_change import AdsChange
from ...models.error import Error
from ...models.set_ads_meta_adset_budget_body import SetAdsMetaAdsetBudgetBody
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
    adset_id: str,
    *,
    body: SetAdsMetaAdsetBudgetBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/connections/{connection_id}/meta/adsets/{adset_id}/budget".format(
            connection_id=quote(str(connection_id), safe=""),
            adset_id=quote(str(adset_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AdsChange | Error | None:
    if response.status_code == 202:
        response_202 = AdsChange.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[AdsChange | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    connection_id: UUID,
    adset_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: SetAdsMetaAdsetBudgetBody,
) -> Response[AdsChange | Error]:
    """Change a Meta ad set's daily budget — the click is the approval (METABUILD).

     Gated on `ads.manage`; audit action `ads.meta_adset_budget_set`. Proposed as a `budgets` change and
    approved in one step, then sent through the gate (kill switches, good standing, the spend ceilings
    weighed against Meta's active daily budgets — a raise past a ceiling is refused, a cut never is),
    with a 30-day Undo that restores the exact previous budget. Sent to Meta in the currency's own units
    (offset 1 or 100). Refusals (`422`): `metaOnly`, `metaNeedsScope`, `metaBadBudget` (zero, or finer
    than the currency's smallest unit), `metaNoSuchAdset`, `metaNoDailyBudget`, `metaBudgetUnchanged`,
    `metaUnknownCurrency`, `metaReadFailed`, `paused`, `killed`, `notInGoodStanding`.

    Args:
        connection_id (UUID):
        adset_id (str):
        body (SetAdsMetaAdsetBudgetBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsChange | Error]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        adset_id=adset_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    adset_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: SetAdsMetaAdsetBudgetBody,
) -> AdsChange | Error | None:
    """Change a Meta ad set's daily budget — the click is the approval (METABUILD).

     Gated on `ads.manage`; audit action `ads.meta_adset_budget_set`. Proposed as a `budgets` change and
    approved in one step, then sent through the gate (kill switches, good standing, the spend ceilings
    weighed against Meta's active daily budgets — a raise past a ceiling is refused, a cut never is),
    with a 30-day Undo that restores the exact previous budget. Sent to Meta in the currency's own units
    (offset 1 or 100). Refusals (`422`): `metaOnly`, `metaNeedsScope`, `metaBadBudget` (zero, or finer
    than the currency's smallest unit), `metaNoSuchAdset`, `metaNoDailyBudget`, `metaBudgetUnchanged`,
    `metaUnknownCurrency`, `metaReadFailed`, `paused`, `killed`, `notInGoodStanding`.

    Args:
        connection_id (UUID):
        adset_id (str):
        body (SetAdsMetaAdsetBudgetBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsChange | Error
    """

    return sync_detailed(
        connection_id=connection_id,
        adset_id=adset_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    adset_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: SetAdsMetaAdsetBudgetBody,
) -> Response[AdsChange | Error]:
    """Change a Meta ad set's daily budget — the click is the approval (METABUILD).

     Gated on `ads.manage`; audit action `ads.meta_adset_budget_set`. Proposed as a `budgets` change and
    approved in one step, then sent through the gate (kill switches, good standing, the spend ceilings
    weighed against Meta's active daily budgets — a raise past a ceiling is refused, a cut never is),
    with a 30-day Undo that restores the exact previous budget. Sent to Meta in the currency's own units
    (offset 1 or 100). Refusals (`422`): `metaOnly`, `metaNeedsScope`, `metaBadBudget` (zero, or finer
    than the currency's smallest unit), `metaNoSuchAdset`, `metaNoDailyBudget`, `metaBudgetUnchanged`,
    `metaUnknownCurrency`, `metaReadFailed`, `paused`, `killed`, `notInGoodStanding`.

    Args:
        connection_id (UUID):
        adset_id (str):
        body (SetAdsMetaAdsetBudgetBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsChange | Error]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        adset_id=adset_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    adset_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: SetAdsMetaAdsetBudgetBody,
) -> AdsChange | Error | None:
    """Change a Meta ad set's daily budget — the click is the approval (METABUILD).

     Gated on `ads.manage`; audit action `ads.meta_adset_budget_set`. Proposed as a `budgets` change and
    approved in one step, then sent through the gate (kill switches, good standing, the spend ceilings
    weighed against Meta's active daily budgets — a raise past a ceiling is refused, a cut never is),
    with a 30-day Undo that restores the exact previous budget. Sent to Meta in the currency's own units
    (offset 1 or 100). Refusals (`422`): `metaOnly`, `metaNeedsScope`, `metaBadBudget` (zero, or finer
    than the currency's smallest unit), `metaNoSuchAdset`, `metaNoDailyBudget`, `metaBudgetUnchanged`,
    `metaUnknownCurrency`, `metaReadFailed`, `paused`, `killed`, `notInGoodStanding`.

    Args:
        connection_id (UUID):
        adset_id (str):
        body (SetAdsMetaAdsetBudgetBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsChange | Error
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            adset_id=adset_id,
            client=client,
            body=body,
        )
    ).parsed
