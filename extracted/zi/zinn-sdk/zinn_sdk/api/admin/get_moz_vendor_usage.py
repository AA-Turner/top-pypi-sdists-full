from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.moz_vendor_usage import MozVendorUsage
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/vendor-usage/moz",
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | MozVendorUsage | None:
    if response.status_code == 200:
        response_200 = MozVendorUsage.from_dict(response.json())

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
) -> Response[Error | MozVendorUsage]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | MozVendorUsage]:
    """The shared Moz API account's usage, expected figures and plan advice (staff).

     s1014 MOZ-V2. One Moz account (Growth Medium) serves V1, V2, ZinnHub and launch. An hourly workflow
    stores a free `quota.lookup` reading; this returns the newest (used / allotted), the daily burn for
    14 days and its 7-day average, the projected month-end, each project's EXPECTED monthly rows (a
    planning figure, never a cap) with what it reported spending (V2's own spend is its call ledger;
    `used` null = that project has not reported), and an upgrade-or-overage advice computed from the
    stored plan prices. Requires staff + `platform.seo.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MozVendorUsage]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | MozVendorUsage | None:
    """The shared Moz API account's usage, expected figures and plan advice (staff).

     s1014 MOZ-V2. One Moz account (Growth Medium) serves V1, V2, ZinnHub and launch. An hourly workflow
    stores a free `quota.lookup` reading; this returns the newest (used / allotted), the daily burn for
    14 days and its 7-day average, the projected month-end, each project's EXPECTED monthly rows (a
    planning figure, never a cap) with what it reported spending (V2's own spend is its call ledger;
    `used` null = that project has not reported), and an upgrade-or-overage advice computed from the
    stored plan prices. Requires staff + `platform.seo.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MozVendorUsage
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | MozVendorUsage]:
    """The shared Moz API account's usage, expected figures and plan advice (staff).

     s1014 MOZ-V2. One Moz account (Growth Medium) serves V1, V2, ZinnHub and launch. An hourly workflow
    stores a free `quota.lookup` reading; this returns the newest (used / allotted), the daily burn for
    14 days and its 7-day average, the projected month-end, each project's EXPECTED monthly rows (a
    planning figure, never a cap) with what it reported spending (V2's own spend is its call ledger;
    `used` null = that project has not reported), and an upgrade-or-overage advice computed from the
    stored plan prices. Requires staff + `platform.seo.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MozVendorUsage]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | MozVendorUsage | None:
    """The shared Moz API account's usage, expected figures and plan advice (staff).

     s1014 MOZ-V2. One Moz account (Growth Medium) serves V1, V2, ZinnHub and launch. An hourly workflow
    stores a free `quota.lookup` reading; this returns the newest (used / allotted), the daily burn for
    14 days and its 7-day average, the projected month-end, each project's EXPECTED monthly rows (a
    planning figure, never a cap) with what it reported spending (V2's own spend is its call ledger;
    `used` null = that project has not reported), and an upgrade-or-overage advice computed from the
    stored plan prices. Requires staff + `platform.seo.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MozVendorUsage
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
