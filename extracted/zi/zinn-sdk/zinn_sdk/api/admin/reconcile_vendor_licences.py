from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.vendor_licence_list import VendorLicenceList
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/vendor-licences/reconcile",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | VendorLicenceList | None:
    if response.status_code == 200:
        response_200 = VendorLicenceList.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | VendorLicenceList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | VendorLicenceList]:
    """Re-check every licence against the vendor now (staff, audit-logged).

     Runs the same read-only reconciliation the six-hourly schedule runs, and returns the refreshed list.
    ⛔ **Buys nothing and releases nothing** — the sweep that finds waste is deliberately not the code
    that acts on it, so a classification bug can never delete a licence off a live box.

    `409` when no licence vendor is configured on this workload: there is genuinely nothing to reconcile
    against, and reporting a clean empty result would be a lie about an unmonitored account. Requires
    staff + `fleet.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | VendorLicenceList]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | VendorLicenceList | None:
    """Re-check every licence against the vendor now (staff, audit-logged).

     Runs the same read-only reconciliation the six-hourly schedule runs, and returns the refreshed list.
    ⛔ **Buys nothing and releases nothing** — the sweep that finds waste is deliberately not the code
    that acts on it, so a classification bug can never delete a licence off a live box.

    `409` when no licence vendor is configured on this workload: there is genuinely nothing to reconcile
    against, and reporting a clean empty result would be a lie about an unmonitored account. Requires
    staff + `fleet.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | VendorLicenceList
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | VendorLicenceList]:
    """Re-check every licence against the vendor now (staff, audit-logged).

     Runs the same read-only reconciliation the six-hourly schedule runs, and returns the refreshed list.
    ⛔ **Buys nothing and releases nothing** — the sweep that finds waste is deliberately not the code
    that acts on it, so a classification bug can never delete a licence off a live box.

    `409` when no licence vendor is configured on this workload: there is genuinely nothing to reconcile
    against, and reporting a clean empty result would be a lie about an unmonitored account. Requires
    staff + `fleet.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | VendorLicenceList]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | VendorLicenceList | None:
    """Re-check every licence against the vendor now (staff, audit-logged).

     Runs the same read-only reconciliation the six-hourly schedule runs, and returns the refreshed list.
    ⛔ **Buys nothing and releases nothing** — the sweep that finds waste is deliberately not the code
    that acts on it, so a classification bug can never delete a licence off a live box.

    `409` when no licence vendor is configured on this workload: there is genuinely nothing to reconcile
    against, and reporting a clean empty result would be a lie about an unmonitored account. Requires
    staff + `fleet.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | VendorLicenceList
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
