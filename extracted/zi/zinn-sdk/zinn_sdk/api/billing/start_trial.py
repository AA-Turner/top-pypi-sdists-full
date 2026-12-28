from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.trial import Trial
from ...models.trial_start import TrialStart
from ...types import Response


def _get_kwargs(
    *,
    body: TrialStart,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/trials",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | Trial | None:
    if response.status_code == 200:
        response_200 = Trial.from_dict(response.json())

        return response_200

    if response.status_code == 201:
        response_201 = Trial.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | Trial]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: TrialStart,
) -> Response[Error | Trial]:
    """Start a free trial on a plan.

     **The endpoint the "Start trial" buttons had nowhere to point at.** Three admin trial endpoints
    existed — list templates, edit a template, staff-extend a trial — and no customer-facing one, so all
    47 CTAs on the public pricing page linked to `?intent=register`: *register first*, which is the
    opposite of what the button says.

    ⛔ `plan_code`, never a product line. Eligibility is a property of the **plan**: cloud and VPS live
    in the same line as plans that do carry a trial, so a line-shaped request could not express "never
    on billable per-instance compute" at all.

    One trial per organization **per product line** (an account may trial WordPress AND PBN, once each),
    enforced by a database constraint as well as a check — so a double-click races safely and the loser
    is refused rather than granted a second trial. Existing and paying customers may trial any line they
    never had; a plan on a line refuses only that line's trial (`refusal.trial.alreadySubscribedLine`).
    ⚖️ 2026-10-21 (ZEAB2): a card-required trial (Developer Hosting — 14 days, or 30 with `campaign:
    zeabur`) is refused with `refusal.trial.cardRequired` until a verified card is on file; the card is
    never charged.

    It spends the account's one trial of that line, so it requires `billing.payment.manage` (the key
    checkout requires); `billing.view` alone is refused with 403. Audit-logged as `trial.started`, with
    who started it.

    Args:
        body (TrialStart):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | Trial]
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
    body: TrialStart,
) -> Error | Trial | None:
    """Start a free trial on a plan.

     **The endpoint the "Start trial" buttons had nowhere to point at.** Three admin trial endpoints
    existed — list templates, edit a template, staff-extend a trial — and no customer-facing one, so all
    47 CTAs on the public pricing page linked to `?intent=register`: *register first*, which is the
    opposite of what the button says.

    ⛔ `plan_code`, never a product line. Eligibility is a property of the **plan**: cloud and VPS live
    in the same line as plans that do carry a trial, so a line-shaped request could not express "never
    on billable per-instance compute" at all.

    One trial per organization **per product line** (an account may trial WordPress AND PBN, once each),
    enforced by a database constraint as well as a check — so a double-click races safely and the loser
    is refused rather than granted a second trial. Existing and paying customers may trial any line they
    never had; a plan on a line refuses only that line's trial (`refusal.trial.alreadySubscribedLine`).
    ⚖️ 2026-10-21 (ZEAB2): a card-required trial (Developer Hosting — 14 days, or 30 with `campaign:
    zeabur`) is refused with `refusal.trial.cardRequired` until a verified card is on file; the card is
    never charged.

    It spends the account's one trial of that line, so it requires `billing.payment.manage` (the key
    checkout requires); `billing.view` alone is refused with 403. Audit-logged as `trial.started`, with
    who started it.

    Args:
        body (TrialStart):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | Trial
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: TrialStart,
) -> Response[Error | Trial]:
    """Start a free trial on a plan.

     **The endpoint the "Start trial" buttons had nowhere to point at.** Three admin trial endpoints
    existed — list templates, edit a template, staff-extend a trial — and no customer-facing one, so all
    47 CTAs on the public pricing page linked to `?intent=register`: *register first*, which is the
    opposite of what the button says.

    ⛔ `plan_code`, never a product line. Eligibility is a property of the **plan**: cloud and VPS live
    in the same line as plans that do carry a trial, so a line-shaped request could not express "never
    on billable per-instance compute" at all.

    One trial per organization **per product line** (an account may trial WordPress AND PBN, once each),
    enforced by a database constraint as well as a check — so a double-click races safely and the loser
    is refused rather than granted a second trial. Existing and paying customers may trial any line they
    never had; a plan on a line refuses only that line's trial (`refusal.trial.alreadySubscribedLine`).
    ⚖️ 2026-10-21 (ZEAB2): a card-required trial (Developer Hosting — 14 days, or 30 with `campaign:
    zeabur`) is refused with `refusal.trial.cardRequired` until a verified card is on file; the card is
    never charged.

    It spends the account's one trial of that line, so it requires `billing.payment.manage` (the key
    checkout requires); `billing.view` alone is refused with 403. Audit-logged as `trial.started`, with
    who started it.

    Args:
        body (TrialStart):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | Trial]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: TrialStart,
) -> Error | Trial | None:
    """Start a free trial on a plan.

     **The endpoint the "Start trial" buttons had nowhere to point at.** Three admin trial endpoints
    existed — list templates, edit a template, staff-extend a trial — and no customer-facing one, so all
    47 CTAs on the public pricing page linked to `?intent=register`: *register first*, which is the
    opposite of what the button says.

    ⛔ `plan_code`, never a product line. Eligibility is a property of the **plan**: cloud and VPS live
    in the same line as plans that do carry a trial, so a line-shaped request could not express "never
    on billable per-instance compute" at all.

    One trial per organization **per product line** (an account may trial WordPress AND PBN, once each),
    enforced by a database constraint as well as a check — so a double-click races safely and the loser
    is refused rather than granted a second trial. Existing and paying customers may trial any line they
    never had; a plan on a line refuses only that line's trial (`refusal.trial.alreadySubscribedLine`).
    ⚖️ 2026-10-21 (ZEAB2): a card-required trial (Developer Hosting — 14 days, or 30 with `campaign:
    zeabur`) is refused with `refusal.trial.cardRequired` until a verified card is on file; the card is
    never charged.

    It spends the account's one trial of that line, so it requires `billing.payment.manage` (the key
    checkout requires); `billing.view` alone is refused with 403. Audit-logged as `trial.started`, with
    who started it.

    Args:
        body (TrialStart):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | Trial
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
