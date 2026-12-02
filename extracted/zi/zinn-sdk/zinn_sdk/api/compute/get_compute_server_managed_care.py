from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_compute_server_managed_care_response_200 import GetComputeServerManagedCareResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    server_id: UUID,
    *,
    currency: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["currency"] = currency

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/compute/servers/{server_id}/managed-care".format(
            server_id=quote(str(server_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GetComputeServerManagedCareResponse200 | None:
    if response.status_code == 200:
        response_200 = GetComputeServerManagedCareResponse200.from_dict(response.json())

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
) -> Response[Error | GetComputeServerManagedCareResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    currency: str | Unset = UNSET,
) -> Response[Error | GetComputeServerManagedCareResponse200]:
    """Who looks after this machine — self-managed or Zinn® Managed — and the care add-on's live price.

     SERVERCARE-r1 (owner 2026-11-11). `management_mode` is `self_managed` (no care add-on: server work
    is the customer's, and a request for it is answered with this add-on), `zinn_managed` (we patch,
    monitor and are on call), or `zinn_managed_paused` (the add-on is held but the account is not in
    good standing, §2.46 — care pauses and resumes by itself on payment). `offer` is the LIVE `managed`
    catalogue row in `currency`. Requires `sites.view`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        currency (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetComputeServerManagedCareResponse200]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
        currency=currency,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    currency: str | Unset = UNSET,
) -> Error | GetComputeServerManagedCareResponse200 | None:
    """Who looks after this machine — self-managed or Zinn® Managed — and the care add-on's live price.

     SERVERCARE-r1 (owner 2026-11-11). `management_mode` is `self_managed` (no care add-on: server work
    is the customer's, and a request for it is answered with this add-on), `zinn_managed` (we patch,
    monitor and are on call), or `zinn_managed_paused` (the add-on is held but the account is not in
    good standing, §2.46 — care pauses and resumes by itself on payment). `offer` is the LIVE `managed`
    catalogue row in `currency`. Requires `sites.view`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        currency (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetComputeServerManagedCareResponse200
    """

    return sync_detailed(
        server_id=server_id,
        client=client,
        currency=currency,
    ).parsed


async def asyncio_detailed(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    currency: str | Unset = UNSET,
) -> Response[Error | GetComputeServerManagedCareResponse200]:
    """Who looks after this machine — self-managed or Zinn® Managed — and the care add-on's live price.

     SERVERCARE-r1 (owner 2026-11-11). `management_mode` is `self_managed` (no care add-on: server work
    is the customer's, and a request for it is answered with this add-on), `zinn_managed` (we patch,
    monitor and are on call), or `zinn_managed_paused` (the add-on is held but the account is not in
    good standing, §2.46 — care pauses and resumes by itself on payment). `offer` is the LIVE `managed`
    catalogue row in `currency`. Requires `sites.view`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        currency (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetComputeServerManagedCareResponse200]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
        currency=currency,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    currency: str | Unset = UNSET,
) -> Error | GetComputeServerManagedCareResponse200 | None:
    """Who looks after this machine — self-managed or Zinn® Managed — and the care add-on's live price.

     SERVERCARE-r1 (owner 2026-11-11). `management_mode` is `self_managed` (no care add-on: server work
    is the customer's, and a request for it is answered with this add-on), `zinn_managed` (we patch,
    monitor and are on call), or `zinn_managed_paused` (the add-on is held but the account is not in
    good standing, §2.46 — care pauses and resumes by itself on payment). `offer` is the LIVE `managed`
    catalogue row in `currency`. Requires `sites.view`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        currency (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetComputeServerManagedCareResponse200
    """

    return (
        await asyncio_detailed(
            server_id=server_id,
            client=client,
            currency=currency,
        )
    ).parsed
