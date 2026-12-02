from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.delete_ads_account_paused_ads_body import DeleteAdsAccountPausedAdsBody
from ...models.delete_ads_account_paused_ads_response_202 import DeleteAdsAccountPausedAdsResponse202
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    connection_id: UUID,
    *,
    body: DeleteAdsAccountPausedAdsBody | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/connections/{connection_id}/paused-ads/delete".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> DeleteAdsAccountPausedAdsResponse202 | Error | None:
    if response.status_code == 202:
        response_202 = DeleteAdsAccountPausedAdsResponse202.from_dict(response.json())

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[DeleteAdsAccountPausedAdsResponse202 | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: DeleteAdsAccountPausedAdsBody | Unset = UNSET,
) -> Response[DeleteAdsAccountPausedAdsResponse202 | Error]:
    """Delete all paused ads of one account (ADMGMT1).

     Gated on `ads.manage`; audit action `ads.paused_ads_delete` (metadata `count`, `started`). Reads the
    paused ads now and makes one approved delete per ad (narrowed to `resources` when given — the list
    the person saw in the preview; an ad no longer paused is left alone), each with its snapshot and
    Rebuild; ONE workflow sends them all. `503` when the workflow could not be started (the changes stay
    approved).

    Args:
        connection_id (UUID):
        body (DeleteAdsAccountPausedAdsBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DeleteAdsAccountPausedAdsResponse202 | Error]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: DeleteAdsAccountPausedAdsBody | Unset = UNSET,
) -> DeleteAdsAccountPausedAdsResponse202 | Error | None:
    """Delete all paused ads of one account (ADMGMT1).

     Gated on `ads.manage`; audit action `ads.paused_ads_delete` (metadata `count`, `started`). Reads the
    paused ads now and makes one approved delete per ad (narrowed to `resources` when given — the list
    the person saw in the preview; an ad no longer paused is left alone), each with its snapshot and
    Rebuild; ONE workflow sends them all. `503` when the workflow could not be started (the changes stay
    approved).

    Args:
        connection_id (UUID):
        body (DeleteAdsAccountPausedAdsBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DeleteAdsAccountPausedAdsResponse202 | Error
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: DeleteAdsAccountPausedAdsBody | Unset = UNSET,
) -> Response[DeleteAdsAccountPausedAdsResponse202 | Error]:
    """Delete all paused ads of one account (ADMGMT1).

     Gated on `ads.manage`; audit action `ads.paused_ads_delete` (metadata `count`, `started`). Reads the
    paused ads now and makes one approved delete per ad (narrowed to `resources` when given — the list
    the person saw in the preview; an ad no longer paused is left alone), each with its snapshot and
    Rebuild; ONE workflow sends them all. `503` when the workflow could not be started (the changes stay
    approved).

    Args:
        connection_id (UUID):
        body (DeleteAdsAccountPausedAdsBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DeleteAdsAccountPausedAdsResponse202 | Error]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: DeleteAdsAccountPausedAdsBody | Unset = UNSET,
) -> DeleteAdsAccountPausedAdsResponse202 | Error | None:
    """Delete all paused ads of one account (ADMGMT1).

     Gated on `ads.manage`; audit action `ads.paused_ads_delete` (metadata `count`, `started`). Reads the
    paused ads now and makes one approved delete per ad (narrowed to `resources` when given — the list
    the person saw in the preview; an ad no longer paused is left alone), each with its snapshot and
    Rebuild; ONE workflow sends them all. `503` when the workflow could not be started (the changes stay
    approved).

    Args:
        connection_id (UUID):
        body (DeleteAdsAccountPausedAdsBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DeleteAdsAccountPausedAdsResponse202 | Error
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
            body=body,
        )
    ).parsed
