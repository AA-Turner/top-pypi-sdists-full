from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.dac_7_overview import Dac7Overview
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    year: int | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["year"] = year

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/marketplace/dac7",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Dac7Overview | Error | None:
    if response.status_code == 200:
        response_200 = Dac7Overview.from_dict(response.json())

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
) -> Response[Dac7Overview | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    year: int | Unset = UNSET,
) -> Response[Dac7Overview | Error]:
    """The DAC7 reporting years and one year's figures (staff).

     docs/298. Zinn Digital® Ltd is a **Reporting Platform Operator** under the Platform Operators (Due
    Diligence and Reporting Requirements) Regulations 2023, so every calendar year's third-party seller
    income must be reported to HMRC by 23:59 on **31 January** following the year.

    Returns each seller's quarterly consideration, fees and activity count, plus which sellers cannot be
    reported because required data is missing. Money is in **integer minor units**; the client formats.

    ⛔ First-party listings — Zinn®'s own — are excluded: we are not a seller to ourselves. The
    discriminator is the sale's frozen `commission_source`, never the vendor's current `is_first_party`
    flag, so marking a vendor first-party later cannot silently drop their real historical income out of
    a past year's return.

    Args:
        year (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Dac7Overview | Error]
    """

    kwargs = _get_kwargs(
        year=year,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    year: int | Unset = UNSET,
) -> Dac7Overview | Error | None:
    """The DAC7 reporting years and one year's figures (staff).

     docs/298. Zinn Digital® Ltd is a **Reporting Platform Operator** under the Platform Operators (Due
    Diligence and Reporting Requirements) Regulations 2023, so every calendar year's third-party seller
    income must be reported to HMRC by 23:59 on **31 January** following the year.

    Returns each seller's quarterly consideration, fees and activity count, plus which sellers cannot be
    reported because required data is missing. Money is in **integer minor units**; the client formats.

    ⛔ First-party listings — Zinn®'s own — are excluded: we are not a seller to ourselves. The
    discriminator is the sale's frozen `commission_source`, never the vendor's current `is_first_party`
    flag, so marking a vendor first-party later cannot silently drop their real historical income out of
    a past year's return.

    Args:
        year (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Dac7Overview | Error
    """

    return sync_detailed(
        client=client,
        year=year,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    year: int | Unset = UNSET,
) -> Response[Dac7Overview | Error]:
    """The DAC7 reporting years and one year's figures (staff).

     docs/298. Zinn Digital® Ltd is a **Reporting Platform Operator** under the Platform Operators (Due
    Diligence and Reporting Requirements) Regulations 2023, so every calendar year's third-party seller
    income must be reported to HMRC by 23:59 on **31 January** following the year.

    Returns each seller's quarterly consideration, fees and activity count, plus which sellers cannot be
    reported because required data is missing. Money is in **integer minor units**; the client formats.

    ⛔ First-party listings — Zinn®'s own — are excluded: we are not a seller to ourselves. The
    discriminator is the sale's frozen `commission_source`, never the vendor's current `is_first_party`
    flag, so marking a vendor first-party later cannot silently drop their real historical income out of
    a past year's return.

    Args:
        year (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Dac7Overview | Error]
    """

    kwargs = _get_kwargs(
        year=year,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    year: int | Unset = UNSET,
) -> Dac7Overview | Error | None:
    """The DAC7 reporting years and one year's figures (staff).

     docs/298. Zinn Digital® Ltd is a **Reporting Platform Operator** under the Platform Operators (Due
    Diligence and Reporting Requirements) Regulations 2023, so every calendar year's third-party seller
    income must be reported to HMRC by 23:59 on **31 January** following the year.

    Returns each seller's quarterly consideration, fees and activity count, plus which sellers cannot be
    reported because required data is missing. Money is in **integer minor units**; the client formats.

    ⛔ First-party listings — Zinn®'s own — are excluded: we are not a seller to ourselves. The
    discriminator is the sale's frozen `commission_source`, never the vendor's current `is_first_party`
    flag, so marking a vendor first-party later cannot silently drop their real historical income out of
    a past year's return.

    Args:
        year (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Dac7Overview | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            year=year,
        )
    ).parsed
