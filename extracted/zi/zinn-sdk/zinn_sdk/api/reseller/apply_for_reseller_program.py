from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.reseller_program import ResellerProgram
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/reseller/program",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ResellerProgram | None:
    if response.status_code == 200:
        response_200 = ResellerProgram.from_dict(response.json())

        return response_200

    if response.status_code == 201:
        response_201 = ResellerProgram.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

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
) -> Response[Error | ResellerProgram]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | ResellerProgram]:
    """Apply to resell Zinn® hosting to your own clients.

     Open sign-up: creates the programme and, in one transaction, activates it and starts the 14-day
    reseller trial (no card). An organization already paying for a reseller plan is activated with no
    trial. When the free-trial abuse check refuses the trial, nothing is activated: the programme stays
    `pending` for a person at Zinn® to review, and the answer is a 422 with
    `refusal.trial.alreadyUsedByYouOrCompany`. During an unpaid trial, wholesale pricing, your own
    payment gateway and client billing need a paid reseller plan. Idempotent — applying twice returns
    the existing programme with 200 rather than a second row. Requires `reseller.manage`. A reseller's
    or agency's own client cannot apply (sub-reselling is off): the answer is a 403 with
    `refusal.reseller.clientCannotApply`, nothing is created, and `GET` reports `can_apply: false` for
    it.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ResellerProgram]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Error | ResellerProgram | None:
    """Apply to resell Zinn® hosting to your own clients.

     Open sign-up: creates the programme and, in one transaction, activates it and starts the 14-day
    reseller trial (no card). An organization already paying for a reseller plan is activated with no
    trial. When the free-trial abuse check refuses the trial, nothing is activated: the programme stays
    `pending` for a person at Zinn® to review, and the answer is a 422 with
    `refusal.trial.alreadyUsedByYouOrCompany`. During an unpaid trial, wholesale pricing, your own
    payment gateway and client billing need a paid reseller plan. Idempotent — applying twice returns
    the existing programme with 200 rather than a second row. Requires `reseller.manage`. A reseller's
    or agency's own client cannot apply (sub-reselling is off): the answer is a 403 with
    `refusal.reseller.clientCannotApply`, nothing is created, and `GET` reports `can_apply: false` for
    it.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ResellerProgram
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | ResellerProgram]:
    """Apply to resell Zinn® hosting to your own clients.

     Open sign-up: creates the programme and, in one transaction, activates it and starts the 14-day
    reseller trial (no card). An organization already paying for a reseller plan is activated with no
    trial. When the free-trial abuse check refuses the trial, nothing is activated: the programme stays
    `pending` for a person at Zinn® to review, and the answer is a 422 with
    `refusal.trial.alreadyUsedByYouOrCompany`. During an unpaid trial, wholesale pricing, your own
    payment gateway and client billing need a paid reseller plan. Idempotent — applying twice returns
    the existing programme with 200 rather than a second row. Requires `reseller.manage`. A reseller's
    or agency's own client cannot apply (sub-reselling is off): the answer is a 403 with
    `refusal.reseller.clientCannotApply`, nothing is created, and `GET` reports `can_apply: false` for
    it.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ResellerProgram]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Error | ResellerProgram | None:
    """Apply to resell Zinn® hosting to your own clients.

     Open sign-up: creates the programme and, in one transaction, activates it and starts the 14-day
    reseller trial (no card). An organization already paying for a reseller plan is activated with no
    trial. When the free-trial abuse check refuses the trial, nothing is activated: the programme stays
    `pending` for a person at Zinn® to review, and the answer is a 422 with
    `refusal.trial.alreadyUsedByYouOrCompany`. During an unpaid trial, wholesale pricing, your own
    payment gateway and client billing need a paid reseller plan. Idempotent — applying twice returns
    the existing programme with 200 rather than a second row. Requires `reseller.manage`. A reseller's
    or agency's own client cannot apply (sub-reselling is off): the answer is a 403 with
    `refusal.reseller.clientCannotApply`, nothing is created, and `GET` reports `can_apply: false` for
    it.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ResellerProgram
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
        )
    ).parsed
