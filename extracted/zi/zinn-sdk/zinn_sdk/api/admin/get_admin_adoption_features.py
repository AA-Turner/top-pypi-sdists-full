from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.adoption_summary import AdoptionSummary
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    window_days: int | Unset = 30,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["window_days"] = window_days

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/adoption/features",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdoptionSummary | Error | None:
    if response.status_code == 200:
        response_200 = AdoptionSummary.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AdoptionSummary | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    window_days: int | Unset = 30,
) -> Response[AdoptionSummary | Error]:
    """Every feature set, and how many organisations actually use it.

     How many organisations use each feature set, on which product lines, and whether they are still
    using it. Requires staff + `analytics.view` — product uptake, not the customer book, so the
    `marketing` role can read it without being able to open a customer account.

    **Every figure is counted from rows a customer's own action created** (each row names its table in
    `signal`), never from a counter the platform increments. An adoption percentage derived from
    instrumentation is a claim about the instrumentation; one derived from `hosting.SiteBackup` rows can
    be listed to anybody who disputes it.

    **A feature with no usage signal reports `instrumented: false` and every count as `null` — never
    `0`.** "Nobody uses this" and "we cannot see whether anybody uses this" are different facts and only
    one of them is reassuring; on a platform where no customer has yet paid, a zero is entirely
    plausible and would be believed.

    `by_line` counts an organisation under **every** product line it touches, so the per-line rows
    deliberately sum to MORE than `estate.orgs`. `estate.mixed_line_orgs` says by how many, so a reader
    who adds them up is told why rather than left to work it out.

    The paid-extras half is in this same payload (`paid`, `paying_not_using`) rather than at its own
    path: purchases and usage are one population counted two ways, and two endpoints would be two
    producers of one number.

    Args:
        window_days (int | Unset):  Default: 30.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdoptionSummary | Error]
    """

    kwargs = _get_kwargs(
        window_days=window_days,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    window_days: int | Unset = 30,
) -> AdoptionSummary | Error | None:
    """Every feature set, and how many organisations actually use it.

     How many organisations use each feature set, on which product lines, and whether they are still
    using it. Requires staff + `analytics.view` — product uptake, not the customer book, so the
    `marketing` role can read it without being able to open a customer account.

    **Every figure is counted from rows a customer's own action created** (each row names its table in
    `signal`), never from a counter the platform increments. An adoption percentage derived from
    instrumentation is a claim about the instrumentation; one derived from `hosting.SiteBackup` rows can
    be listed to anybody who disputes it.

    **A feature with no usage signal reports `instrumented: false` and every count as `null` — never
    `0`.** "Nobody uses this" and "we cannot see whether anybody uses this" are different facts and only
    one of them is reassuring; on a platform where no customer has yet paid, a zero is entirely
    plausible and would be believed.

    `by_line` counts an organisation under **every** product line it touches, so the per-line rows
    deliberately sum to MORE than `estate.orgs`. `estate.mixed_line_orgs` says by how many, so a reader
    who adds them up is told why rather than left to work it out.

    The paid-extras half is in this same payload (`paid`, `paying_not_using`) rather than at its own
    path: purchases and usage are one population counted two ways, and two endpoints would be two
    producers of one number.

    Args:
        window_days (int | Unset):  Default: 30.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdoptionSummary | Error
    """

    return sync_detailed(
        client=client,
        window_days=window_days,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    window_days: int | Unset = 30,
) -> Response[AdoptionSummary | Error]:
    """Every feature set, and how many organisations actually use it.

     How many organisations use each feature set, on which product lines, and whether they are still
    using it. Requires staff + `analytics.view` — product uptake, not the customer book, so the
    `marketing` role can read it without being able to open a customer account.

    **Every figure is counted from rows a customer's own action created** (each row names its table in
    `signal`), never from a counter the platform increments. An adoption percentage derived from
    instrumentation is a claim about the instrumentation; one derived from `hosting.SiteBackup` rows can
    be listed to anybody who disputes it.

    **A feature with no usage signal reports `instrumented: false` and every count as `null` — never
    `0`.** "Nobody uses this" and "we cannot see whether anybody uses this" are different facts and only
    one of them is reassuring; on a platform where no customer has yet paid, a zero is entirely
    plausible and would be believed.

    `by_line` counts an organisation under **every** product line it touches, so the per-line rows
    deliberately sum to MORE than `estate.orgs`. `estate.mixed_line_orgs` says by how many, so a reader
    who adds them up is told why rather than left to work it out.

    The paid-extras half is in this same payload (`paid`, `paying_not_using`) rather than at its own
    path: purchases and usage are one population counted two ways, and two endpoints would be two
    producers of one number.

    Args:
        window_days (int | Unset):  Default: 30.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdoptionSummary | Error]
    """

    kwargs = _get_kwargs(
        window_days=window_days,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    window_days: int | Unset = 30,
) -> AdoptionSummary | Error | None:
    """Every feature set, and how many organisations actually use it.

     How many organisations use each feature set, on which product lines, and whether they are still
    using it. Requires staff + `analytics.view` — product uptake, not the customer book, so the
    `marketing` role can read it without being able to open a customer account.

    **Every figure is counted from rows a customer's own action created** (each row names its table in
    `signal`), never from a counter the platform increments. An adoption percentage derived from
    instrumentation is a claim about the instrumentation; one derived from `hosting.SiteBackup` rows can
    be listed to anybody who disputes it.

    **A feature with no usage signal reports `instrumented: false` and every count as `null` — never
    `0`.** "Nobody uses this" and "we cannot see whether anybody uses this" are different facts and only
    one of them is reassuring; on a platform where no customer has yet paid, a zero is entirely
    plausible and would be believed.

    `by_line` counts an organisation under **every** product line it touches, so the per-line rows
    deliberately sum to MORE than `estate.orgs`. `estate.mixed_line_orgs` says by how many, so a reader
    who adds them up is told why rather than left to work it out.

    The paid-extras half is in this same payload (`paid`, `paying_not_using`) rather than at its own
    path: purchases and usage are one population counted two ways, and two endpoints would be two
    producers of one number.

    Args:
        window_days (int | Unset):  Default: 30.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdoptionSummary | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            window_days=window_days,
        )
    ).parsed
