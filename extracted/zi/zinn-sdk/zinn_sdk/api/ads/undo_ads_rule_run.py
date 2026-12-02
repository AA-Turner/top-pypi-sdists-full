from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.undo_ads_rule_run_response_202 import UndoAdsRuleRunResponse202
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
    rule_id: UUID,
    run_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/connections/{connection_id}/rules/{rule_id}/runs/{run_id}/undo".format(
            connection_id=quote(str(connection_id), safe=""),
            rule_id=quote(str(rule_id), safe=""),
            run_id=quote(str(run_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | UndoAdsRuleRunResponse202 | None:
    if response.status_code == 202:
        response_202 = UndoAdsRuleRunResponse202.from_dict(response.json())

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


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | UndoAdsRuleRunResponse202]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    connection_id: UUID,
    rule_id: UUID,
    run_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | UndoAdsRuleRunResponse202]:
    """Undo every change one run made, within 30 days (za-196).

     Gated on `ads.manage`; audit action `ads.rule_undo_run`. Each applied change of the run that can
    still be undone (30 days) is put back by the undo workflow; `count` is how many were started. `422
    nothingToUndo` when none can.

    Args:
        connection_id (UUID):
        rule_id (UUID):
        run_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | UndoAdsRuleRunResponse202]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        rule_id=rule_id,
        run_id=run_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    rule_id: UUID,
    run_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | UndoAdsRuleRunResponse202 | None:
    """Undo every change one run made, within 30 days (za-196).

     Gated on `ads.manage`; audit action `ads.rule_undo_run`. Each applied change of the run that can
    still be undone (30 days) is put back by the undo workflow; `count` is how many were started. `422
    nothingToUndo` when none can.

    Args:
        connection_id (UUID):
        rule_id (UUID):
        run_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | UndoAdsRuleRunResponse202
    """

    return sync_detailed(
        connection_id=connection_id,
        rule_id=rule_id,
        run_id=run_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    rule_id: UUID,
    run_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | UndoAdsRuleRunResponse202]:
    """Undo every change one run made, within 30 days (za-196).

     Gated on `ads.manage`; audit action `ads.rule_undo_run`. Each applied change of the run that can
    still be undone (30 days) is put back by the undo workflow; `count` is how many were started. `422
    nothingToUndo` when none can.

    Args:
        connection_id (UUID):
        rule_id (UUID):
        run_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | UndoAdsRuleRunResponse202]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        rule_id=rule_id,
        run_id=run_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    rule_id: UUID,
    run_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | UndoAdsRuleRunResponse202 | None:
    """Undo every change one run made, within 30 days (za-196).

     Gated on `ads.manage`; audit action `ads.rule_undo_run`. Each applied change of the run that can
    still be undone (30 days) is put back by the undo workflow; `count` is how many were started. `422
    nothingToUndo` when none can.

    Args:
        connection_id (UUID):
        rule_id (UUID):
        run_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | UndoAdsRuleRunResponse202
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            rule_id=rule_id,
            run_id=run_id,
            client=client,
        )
    ).parsed
