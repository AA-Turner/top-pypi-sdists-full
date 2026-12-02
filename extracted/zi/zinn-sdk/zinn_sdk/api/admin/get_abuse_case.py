from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_abuse_case_envelope import AdminAbuseCaseEnvelope
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    report_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/abuse-cases/{report_id}".format(
            report_id=quote(str(report_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminAbuseCaseEnvelope | Error | None:
    if response.status_code == 200:
        response_200 = AdminAbuseCaseEnvelope.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AdminAbuseCaseEnvelope | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    report_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdminAbuseCaseEnvelope | Error]:
    """One phishing case, the target of the alert's review link (staff).

     docs/1050 §1. Requires staff + `abuse.view`. The facts the phishing alert carried, read again now
    (site, plan, trial, first payments, sign-up source, the detector's signals and brands, Google Ads
    conversion uploads), plus the current report, site and account status, whether the account is fenced
    or established, and its active ban. No identifier (e-mail, IP, payer id) is returned.

    Args:
        report_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminAbuseCaseEnvelope | Error]
    """

    kwargs = _get_kwargs(
        report_id=report_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    report_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> AdminAbuseCaseEnvelope | Error | None:
    """One phishing case, the target of the alert's review link (staff).

     docs/1050 §1. Requires staff + `abuse.view`. The facts the phishing alert carried, read again now
    (site, plan, trial, first payments, sign-up source, the detector's signals and brands, Google Ads
    conversion uploads), plus the current report, site and account status, whether the account is fenced
    or established, and its active ban. No identifier (e-mail, IP, payer id) is returned.

    Args:
        report_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminAbuseCaseEnvelope | Error
    """

    return sync_detailed(
        report_id=report_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    report_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdminAbuseCaseEnvelope | Error]:
    """One phishing case, the target of the alert's review link (staff).

     docs/1050 §1. Requires staff + `abuse.view`. The facts the phishing alert carried, read again now
    (site, plan, trial, first payments, sign-up source, the detector's signals and brands, Google Ads
    conversion uploads), plus the current report, site and account status, whether the account is fenced
    or established, and its active ban. No identifier (e-mail, IP, payer id) is returned.

    Args:
        report_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminAbuseCaseEnvelope | Error]
    """

    kwargs = _get_kwargs(
        report_id=report_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    report_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> AdminAbuseCaseEnvelope | Error | None:
    """One phishing case, the target of the alert's review link (staff).

     docs/1050 §1. Requires staff + `abuse.view`. The facts the phishing alert carried, read again now
    (site, plan, trial, first payments, sign-up source, the detector's signals and brands, Google Ads
    conversion uploads), plus the current report, site and account status, whether the account is fenced
    or established, and its active ban. No identifier (e-mail, IP, payer id) is returned.

    Args:
        report_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminAbuseCaseEnvelope | Error
    """

    return (
        await asyncio_detailed(
            report_id=report_id,
            client=client,
        )
    ).parsed
