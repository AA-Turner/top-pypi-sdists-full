from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.claim_compute_trial_credit_request import ClaimComputeTrialCreditRequest
from ...models.compute_trial_credit import ComputeTrialCredit
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: ClaimComputeTrialCreditRequest | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/compute/trial-credit",
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ComputeTrialCredit | Error | None:
    if response.status_code == 201:
        response_201 = ComputeTrialCredit.from_dict(response.json())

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
) -> Response[ComputeTrialCredit | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ClaimComputeTrialCreditRequest | Unset = UNSET,
) -> Response[ComputeTrialCredit | Error]:
    """Claim the one-time Cloud trial credit.

     For a new customer with a confirmed e-mail address and a verified card on file. Nothing is charged.
    One per person, card and browser across accounts; refused with 422 and the reason otherwise.

    Args:
        body (ClaimComputeTrialCreditRequest | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeTrialCredit | Error]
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
    body: ClaimComputeTrialCreditRequest | Unset = UNSET,
) -> ComputeTrialCredit | Error | None:
    """Claim the one-time Cloud trial credit.

     For a new customer with a confirmed e-mail address and a verified card on file. Nothing is charged.
    One per person, card and browser across accounts; refused with 422 and the reason otherwise.

    Args:
        body (ClaimComputeTrialCreditRequest | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeTrialCredit | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ClaimComputeTrialCreditRequest | Unset = UNSET,
) -> Response[ComputeTrialCredit | Error]:
    """Claim the one-time Cloud trial credit.

     For a new customer with a confirmed e-mail address and a verified card on file. Nothing is charged.
    One per person, card and browser across accounts; refused with 422 and the reason otherwise.

    Args:
        body (ClaimComputeTrialCreditRequest | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeTrialCredit | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: ClaimComputeTrialCreditRequest | Unset = UNSET,
) -> ComputeTrialCredit | Error | None:
    """Claim the one-time Cloud trial credit.

     For a new customer with a confirmed e-mail address and a verified card on file. Nothing is charged.
    One per person, card and browser across accounts; refused with 422 and the reason otherwise.

    Args:
        body (ClaimComputeTrialCreditRequest | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeTrialCredit | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
