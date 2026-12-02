from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    year: int,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/marketplace/dac7/{year}/xml".format(
            year=quote(str(year), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | None:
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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    year: int,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error]:
    """The submittable OECD DPI XML for one reporting year (staff).

     An XML file conforming to the **OECD DPI XML Schema v1.0**, which is what HMRC's digital platform
    reporting service accepts. The file name equals the `MessageRefId` inside it, as HMRC requires.

    ⛔ **Refuses with 422 rather than omitting a seller.** If any seller's DAC7 data is incomplete the
    whole file is refused, naming them: dropping them would produce a file HMRC accepts and that is
    *wrong* — an under-report, which is worse than a late report and is not correctable by filing later.

    ⛔ The file carries sellers' tax identifiers, dates of birth, addresses and payout accounts
    **unmasked**, because HMRC asks for them unmasked. Every download is audit-logged and the file is
    generated on request, never stored.

    Args:
        year (int):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error]
    """

    kwargs = _get_kwargs(
        year=year,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    year: int,
    *,
    client: AuthenticatedClient | Client,
) -> Error | None:
    """The submittable OECD DPI XML for one reporting year (staff).

     An XML file conforming to the **OECD DPI XML Schema v1.0**, which is what HMRC's digital platform
    reporting service accepts. The file name equals the `MessageRefId` inside it, as HMRC requires.

    ⛔ **Refuses with 422 rather than omitting a seller.** If any seller's DAC7 data is incomplete the
    whole file is refused, naming them: dropping them would produce a file HMRC accepts and that is
    *wrong* — an under-report, which is worse than a late report and is not correctable by filing later.

    ⛔ The file carries sellers' tax identifiers, dates of birth, addresses and payout accounts
    **unmasked**, because HMRC asks for them unmasked. Every download is audit-logged and the file is
    generated on request, never stored.

    Args:
        year (int):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error
    """

    return sync_detailed(
        year=year,
        client=client,
    ).parsed


async def asyncio_detailed(
    year: int,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error]:
    """The submittable OECD DPI XML for one reporting year (staff).

     An XML file conforming to the **OECD DPI XML Schema v1.0**, which is what HMRC's digital platform
    reporting service accepts. The file name equals the `MessageRefId` inside it, as HMRC requires.

    ⛔ **Refuses with 422 rather than omitting a seller.** If any seller's DAC7 data is incomplete the
    whole file is refused, naming them: dropping them would produce a file HMRC accepts and that is
    *wrong* — an under-report, which is worse than a late report and is not correctable by filing later.

    ⛔ The file carries sellers' tax identifiers, dates of birth, addresses and payout accounts
    **unmasked**, because HMRC asks for them unmasked. Every download is audit-logged and the file is
    generated on request, never stored.

    Args:
        year (int):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error]
    """

    kwargs = _get_kwargs(
        year=year,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    year: int,
    *,
    client: AuthenticatedClient | Client,
) -> Error | None:
    """The submittable OECD DPI XML for one reporting year (staff).

     An XML file conforming to the **OECD DPI XML Schema v1.0**, which is what HMRC's digital platform
    reporting service accepts. The file name equals the `MessageRefId` inside it, as HMRC requires.

    ⛔ **Refuses with 422 rather than omitting a seller.** If any seller's DAC7 data is incomplete the
    whole file is refused, naming them: dropping them would produce a file HMRC accepts and that is
    *wrong* — an under-report, which is worse than a late report and is not correctable by filing later.

    ⛔ The file carries sellers' tax identifiers, dates of birth, addresses and payout accounts
    **unmasked**, because HMRC asks for them unmasked. Every download is audit-logged and the file is
    generated on request, never stored.

    Args:
        year (int):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error
    """

    return (
        await asyncio_detailed(
            year=year,
            client=client,
        )
    ).parsed
