from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.store_consent_batch import StoreConsentBatch
from ...models.store_consents_recorded import StoreConsentsRecorded
from ...types import Response


def _get_kwargs(
    *,
    body: StoreConsentBatch,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/store-connect/consents",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | StoreConsentsRecorded | None:
    if response.status_code == 200:
        response_200 = StoreConsentsRecorded.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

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
) -> Response[Error | StoreConsentsRecorded]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: StoreConsentBatch,
) -> Response[Error | StoreConsentsRecorded]:
    """The store plugin records the shopper's checkout opt-ins, per channel and purpose.

     Store token only. A batch of 1-100 ticks (docs/1297 §8, §9), one row per phone + channel + purpose,
    upserted. `updates` (order updates, transactional) never puts a shopper into a Campaigns list or
    marketing send; `marketing` is kept for the store to use by choice. `withdrawn: true` records an un-
    tick or a STOP. `evidence` keeps the wording the shopper saw (at most 10 keys).

    Args:
        body (StoreConsentBatch):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StoreConsentsRecorded]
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
    body: StoreConsentBatch,
) -> Error | StoreConsentsRecorded | None:
    """The store plugin records the shopper's checkout opt-ins, per channel and purpose.

     Store token only. A batch of 1-100 ticks (docs/1297 §8, §9), one row per phone + channel + purpose,
    upserted. `updates` (order updates, transactional) never puts a shopper into a Campaigns list or
    marketing send; `marketing` is kept for the store to use by choice. `withdrawn: true` records an un-
    tick or a STOP. `evidence` keeps the wording the shopper saw (at most 10 keys).

    Args:
        body (StoreConsentBatch):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StoreConsentsRecorded
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: StoreConsentBatch,
) -> Response[Error | StoreConsentsRecorded]:
    """The store plugin records the shopper's checkout opt-ins, per channel and purpose.

     Store token only. A batch of 1-100 ticks (docs/1297 §8, §9), one row per phone + channel + purpose,
    upserted. `updates` (order updates, transactional) never puts a shopper into a Campaigns list or
    marketing send; `marketing` is kept for the store to use by choice. `withdrawn: true` records an un-
    tick or a STOP. `evidence` keeps the wording the shopper saw (at most 10 keys).

    Args:
        body (StoreConsentBatch):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StoreConsentsRecorded]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: StoreConsentBatch,
) -> Error | StoreConsentsRecorded | None:
    """The store plugin records the shopper's checkout opt-ins, per channel and purpose.

     Store token only. A batch of 1-100 ticks (docs/1297 §8, §9), one row per phone + channel + purpose,
    upserted. `updates` (order updates, transactional) never puts a shopper into a Campaigns list or
    marketing send; `marketing` is kept for the store to use by choice. `withdrawn: true` records an un-
    tick or a STOP. `evidence` keeps the wording the shopper saw (at most 10 keys).

    Args:
        body (StoreConsentBatch):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StoreConsentsRecorded
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
