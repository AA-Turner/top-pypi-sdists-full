from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.reseller_dunning import ResellerDunning
from ...models.reseller_dunning_publish import ResellerDunningPublish
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: ResellerDunningPublish,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/reseller/dunning",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ResellerDunning | None:
    if response.status_code == 201:
        response_201 = ResellerDunning.from_dict(response.json())

        return response_201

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
) -> Response[Error | ResellerDunning]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ResellerDunningPublish,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | ResellerDunning]:
    """Publish the next version of your ladder.

     Publishing, never editing. A ladder changed while customers are halfway up it must not change what
    those customers were already told, so every save is a new immutable version and runs already
    climbing keep the one they started on. A 422 carries the validator's own sentence, naming which rung
    is wrong and why - a `warn` whose grace disagrees with the next rung would tell a customer a
    deadline that is not the deadline. Requires `reseller.manage`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ResellerDunningPublish):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ResellerDunning]
    """

    kwargs = _get_kwargs(
        body=body,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: ResellerDunningPublish,
    org_id: UUID | Unset = UNSET,
) -> Error | ResellerDunning | None:
    """Publish the next version of your ladder.

     Publishing, never editing. A ladder changed while customers are halfway up it must not change what
    those customers were already told, so every save is a new immutable version and runs already
    climbing keep the one they started on. A 422 carries the validator's own sentence, naming which rung
    is wrong and why - a `warn` whose grace disagrees with the next rung would tell a customer a
    deadline that is not the deadline. Requires `reseller.manage`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ResellerDunningPublish):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ResellerDunning
    """

    return sync_detailed(
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ResellerDunningPublish,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | ResellerDunning]:
    """Publish the next version of your ladder.

     Publishing, never editing. A ladder changed while customers are halfway up it must not change what
    those customers were already told, so every save is a new immutable version and runs already
    climbing keep the one they started on. A 422 carries the validator's own sentence, naming which rung
    is wrong and why - a `warn` whose grace disagrees with the next rung would tell a customer a
    deadline that is not the deadline. Requires `reseller.manage`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ResellerDunningPublish):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ResellerDunning]
    """

    kwargs = _get_kwargs(
        body=body,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: ResellerDunningPublish,
    org_id: UUID | Unset = UNSET,
) -> Error | ResellerDunning | None:
    """Publish the next version of your ladder.

     Publishing, never editing. A ladder changed while customers are halfway up it must not change what
    those customers were already told, so every save is a new immutable version and runs already
    climbing keep the one they started on. A 422 carries the validator's own sentence, naming which rung
    is wrong and why - a `warn` whose grace disagrees with the next rung would tell a customer a
    deadline that is not the deadline. Requires `reseller.manage`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ResellerDunningPublish):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ResellerDunning
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
