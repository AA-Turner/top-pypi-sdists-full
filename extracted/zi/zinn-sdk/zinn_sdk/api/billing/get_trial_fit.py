from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_trial_fit_response_200 import GetTrialFitResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    plan_code: str,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["plan_code"] = plan_code

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/trials/fit",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GetTrialFitResponse200 | None:
    if response.status_code == 200:
        response_200 = GetTrialFitResponse200.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | GetTrialFitResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    plan_code: str,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | GetTrialFitResponse200]:
    """Will this plan hold the sites the organization's trial built?

     ANS-OVERCAP (coordinator ruling 2026-12-05). A trial converted onto a plan that holds fewer sites
    than it built adopts only up to the plan's room (the customer's picks first, else the oldest); the
    rest are paused, never deleted, and resume on an upgrade. Checkout reads this BEFORE payment to
    warn, offer the plan that holds them all, and let the customer pick which sites to keep. `data` is
    null when the organization has no active trial on the plan's line. Nothing here charges or moves a
    site.

    Args:
        plan_code (str):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetTrialFitResponse200]
    """

    kwargs = _get_kwargs(
        plan_code=plan_code,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    plan_code: str,
    org_id: UUID | Unset = UNSET,
) -> Error | GetTrialFitResponse200 | None:
    """Will this plan hold the sites the organization's trial built?

     ANS-OVERCAP (coordinator ruling 2026-12-05). A trial converted onto a plan that holds fewer sites
    than it built adopts only up to the plan's room (the customer's picks first, else the oldest); the
    rest are paused, never deleted, and resume on an upgrade. Checkout reads this BEFORE payment to
    warn, offer the plan that holds them all, and let the customer pick which sites to keep. `data` is
    null when the organization has no active trial on the plan's line. Nothing here charges or moves a
    site.

    Args:
        plan_code (str):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetTrialFitResponse200
    """

    return sync_detailed(
        client=client,
        plan_code=plan_code,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    plan_code: str,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | GetTrialFitResponse200]:
    """Will this plan hold the sites the organization's trial built?

     ANS-OVERCAP (coordinator ruling 2026-12-05). A trial converted onto a plan that holds fewer sites
    than it built adopts only up to the plan's room (the customer's picks first, else the oldest); the
    rest are paused, never deleted, and resume on an upgrade. Checkout reads this BEFORE payment to
    warn, offer the plan that holds them all, and let the customer pick which sites to keep. `data` is
    null when the organization has no active trial on the plan's line. Nothing here charges or moves a
    site.

    Args:
        plan_code (str):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetTrialFitResponse200]
    """

    kwargs = _get_kwargs(
        plan_code=plan_code,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    plan_code: str,
    org_id: UUID | Unset = UNSET,
) -> Error | GetTrialFitResponse200 | None:
    """Will this plan hold the sites the organization's trial built?

     ANS-OVERCAP (coordinator ruling 2026-12-05). A trial converted onto a plan that holds fewer sites
    than it built adopts only up to the plan's room (the customer's picks first, else the oldest); the
    rest are paused, never deleted, and resume on an upgrade. Checkout reads this BEFORE payment to
    warn, offer the plan that holds them all, and let the customer pick which sites to keep. `data` is
    null when the organization has no active trial on the plan's line. Nothing here charges or moves a
    site.

    Args:
        plan_code (str):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetTrialFitResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            plan_code=plan_code,
            org_id=org_id,
        )
    ).parsed
