from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.trial_eligibility import TrialEligibility
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    device_id: str | Unset = UNSET,
    plan_code: str,
    campaign: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
    locale: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["device_id"] = device_id

    params["plan_code"] = plan_code

    params["campaign"] = campaign

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params["locale"] = locale

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/trials/eligibility",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | TrialEligibility | None:
    if response.status_code == 200:
        response_200 = TrialEligibility.from_dict(response.json())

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
) -> Response[Error | TrialEligibility]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    device_id: str | Unset = UNSET,
    plan_code: str,
    campaign: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
    locale: str | Unset = UNSET,
) -> Response[Error | TrialEligibility]:
    """Can this organization start a trial on this plan, and on what terms?

     Lets a CTA be honest **before** it is clicked. Without it the only way to learn that a plan has no
    trial, or that this organization has already had one, is to press the button and read a 422 — which
    is how a "Start free trial" button that cannot start a free trial stays on a pricing page for
    months.

    `reason` distinguishes the cases deliberately: "this plan has no trial" and "you have already had
    yours" lead a customer to do completely different things, and a bare `eligible: false` would
    collapse them into one shrug.

    Args:
        device_id (str | Unset):
        plan_code (str):
        campaign (str | Unset):
        org_id (UUID | Unset):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TrialEligibility]
    """

    kwargs = _get_kwargs(
        device_id=device_id,
        plan_code=plan_code,
        campaign=campaign,
        org_id=org_id,
        locale=locale,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    device_id: str | Unset = UNSET,
    plan_code: str,
    campaign: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
    locale: str | Unset = UNSET,
) -> Error | TrialEligibility | None:
    """Can this organization start a trial on this plan, and on what terms?

     Lets a CTA be honest **before** it is clicked. Without it the only way to learn that a plan has no
    trial, or that this organization has already had one, is to press the button and read a 422 — which
    is how a "Start free trial" button that cannot start a free trial stays on a pricing page for
    months.

    `reason` distinguishes the cases deliberately: "this plan has no trial" and "you have already had
    yours" lead a customer to do completely different things, and a bare `eligible: false` would
    collapse them into one shrug.

    Args:
        device_id (str | Unset):
        plan_code (str):
        campaign (str | Unset):
        org_id (UUID | Unset):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TrialEligibility
    """

    return sync_detailed(
        client=client,
        device_id=device_id,
        plan_code=plan_code,
        campaign=campaign,
        org_id=org_id,
        locale=locale,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    device_id: str | Unset = UNSET,
    plan_code: str,
    campaign: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
    locale: str | Unset = UNSET,
) -> Response[Error | TrialEligibility]:
    """Can this organization start a trial on this plan, and on what terms?

     Lets a CTA be honest **before** it is clicked. Without it the only way to learn that a plan has no
    trial, or that this organization has already had one, is to press the button and read a 422 — which
    is how a "Start free trial" button that cannot start a free trial stays on a pricing page for
    months.

    `reason` distinguishes the cases deliberately: "this plan has no trial" and "you have already had
    yours" lead a customer to do completely different things, and a bare `eligible: false` would
    collapse them into one shrug.

    Args:
        device_id (str | Unset):
        plan_code (str):
        campaign (str | Unset):
        org_id (UUID | Unset):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TrialEligibility]
    """

    kwargs = _get_kwargs(
        device_id=device_id,
        plan_code=plan_code,
        campaign=campaign,
        org_id=org_id,
        locale=locale,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    device_id: str | Unset = UNSET,
    plan_code: str,
    campaign: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
    locale: str | Unset = UNSET,
) -> Error | TrialEligibility | None:
    """Can this organization start a trial on this plan, and on what terms?

     Lets a CTA be honest **before** it is clicked. Without it the only way to learn that a plan has no
    trial, or that this organization has already had one, is to press the button and read a 422 — which
    is how a "Start free trial" button that cannot start a free trial stays on a pricing page for
    months.

    `reason` distinguishes the cases deliberately: "this plan has no trial" and "you have already had
    yours" lead a customer to do completely different things, and a bare `eligible: false` would
    collapse them into one shrug.

    Args:
        device_id (str | Unset):
        plan_code (str):
        campaign (str | Unset):
        org_id (UUID | Unset):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TrialEligibility
    """

    return (
        await asyncio_detailed(
            client=client,
            device_id=device_id,
            plan_code=plan_code,
            campaign=campaign,
            org_id=org_id,
            locale=locale,
        )
    ).parsed
