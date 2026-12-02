from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_domain_vetting import AdminDomainVetting
from ...models.error import Error
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/domain-vetting",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminDomainVetting | Error | None:
    if response.status_code == 200:
        response_200 = AdminDomainVetting.from_dict(response.json())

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
) -> Response[AdminDomainVetting | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdminDomainVetting | Error]:
    """What domain vetting is doing and what it costs us (staff).

     s1014 DOMAINS — V1 `zinnvet/staff_views.py` parity. Reports by status and our vendor cost for the
    last 1, 7 and 30 days, credits moved by kind (sold, used, refunded, free with an aged domain, taken
    back, staff adjustments), the 20 orgs that ran the most reports in 30 days, and the 50 newest
    reports. From our own rows; nothing calls a vendor. Requires staff + `billing.view` or
    `marketplace.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminDomainVetting | Error]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> AdminDomainVetting | Error | None:
    """What domain vetting is doing and what it costs us (staff).

     s1014 DOMAINS — V1 `zinnvet/staff_views.py` parity. Reports by status and our vendor cost for the
    last 1, 7 and 30 days, credits moved by kind (sold, used, refunded, free with an aged domain, taken
    back, staff adjustments), the 20 orgs that ran the most reports in 30 days, and the 50 newest
    reports. From our own rows; nothing calls a vendor. Requires staff + `billing.view` or
    `marketplace.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminDomainVetting | Error
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdminDomainVetting | Error]:
    """What domain vetting is doing and what it costs us (staff).

     s1014 DOMAINS — V1 `zinnvet/staff_views.py` parity. Reports by status and our vendor cost for the
    last 1, 7 and 30 days, credits moved by kind (sold, used, refunded, free with an aged domain, taken
    back, staff adjustments), the 20 orgs that ran the most reports in 30 days, and the 50 newest
    reports. From our own rows; nothing calls a vendor. Requires staff + `billing.view` or
    `marketplace.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminDomainVetting | Error]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> AdminDomainVetting | Error | None:
    """What domain vetting is doing and what it costs us (staff).

     s1014 DOMAINS — V1 `zinnvet/staff_views.py` parity. Reports by status and our vendor cost for the
    last 1, 7 and 30 days, credits moved by kind (sold, used, refunded, free with an aged domain, taken
    back, staff adjustments), the 20 orgs that ran the most reports in 30 days, and the 50 newest
    reports. From our own rows; nothing calls a vendor. Requires staff + `billing.view` or
    `marketplace.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminDomainVetting | Error
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
