from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.content_run_schedule_quote import ContentRunScheduleQuote
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    interval_hours: int | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["interval_hours"] = interval_hours

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/content/run-schedules/quote",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ContentRunScheduleQuote | Error | None:
    if response.status_code == 200:
        response_200 = ContentRunScheduleQuote.from_dict(response.json())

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
) -> Response[ContentRunScheduleQuote | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    interval_hours: int | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Response[ContentRunScheduleQuote | Error]:
    """What a posting schedule costs per run and per month, before saving it.

     Reads and spends nothing. The figure is the median of what this organisation was really charged for
    its last articles, or an estimate from the model price list when it has none yet (`basis` says
    which). Gated on `links.view`.

    Args:
        interval_hours (int | Unset):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContentRunScheduleQuote | Error]
    """

    kwargs = _get_kwargs(
        interval_hours=interval_hours,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    interval_hours: int | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> ContentRunScheduleQuote | Error | None:
    """What a posting schedule costs per run and per month, before saving it.

     Reads and spends nothing. The figure is the median of what this organisation was really charged for
    its last articles, or an estimate from the model price list when it has none yet (`basis` says
    which). Gated on `links.view`.

    Args:
        interval_hours (int | Unset):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContentRunScheduleQuote | Error
    """

    return sync_detailed(
        client=client,
        interval_hours=interval_hours,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    interval_hours: int | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Response[ContentRunScheduleQuote | Error]:
    """What a posting schedule costs per run and per month, before saving it.

     Reads and spends nothing. The figure is the median of what this organisation was really charged for
    its last articles, or an estimate from the model price list when it has none yet (`basis` says
    which). Gated on `links.view`.

    Args:
        interval_hours (int | Unset):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContentRunScheduleQuote | Error]
    """

    kwargs = _get_kwargs(
        interval_hours=interval_hours,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    interval_hours: int | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> ContentRunScheduleQuote | Error | None:
    """What a posting schedule costs per run and per month, before saving it.

     Reads and spends nothing. The figure is the median of what this organisation was really charged for
    its last articles, or an estimate from the model price list when it has none yet (`basis` says
    which). Gated on `links.view`.

    Args:
        interval_hours (int | Unset):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContentRunScheduleQuote | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            interval_hours=interval_hours,
            org_id=org_id,
        )
    ).parsed
