from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.xero_settings import XeroSettings
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/accounting/xero/settings",
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | XeroSettings | None:
    if response.status_code == 200:
        response_200 = XeroSettings.from_dict(response.json())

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
) -> Response[Error | XeroSettings]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | XeroSettings]:
    """The Xero account codes and tax-rate mapping (staff).

     docs/76 §3.3. ⛔ **This is how VAT is switched on without a deploy** — `CLAUDE.md` §2.35 requires a
    decision to be applied by changing a row, not by changing a comment. The map is seeded to `No VAT`
    for every treatment because Zinn Digital® is not VAT-registered; registering means editing these
    rows, and they can be staged and reviewed before the date they take effect.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | XeroSettings]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | XeroSettings | None:
    """The Xero account codes and tax-rate mapping (staff).

     docs/76 §3.3. ⛔ **This is how VAT is switched on without a deploy** — `CLAUDE.md` §2.35 requires a
    decision to be applied by changing a row, not by changing a comment. The map is seeded to `No VAT`
    for every treatment because Zinn Digital® is not VAT-registered; registering means editing these
    rows, and they can be staged and reviewed before the date they take effect.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | XeroSettings
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | XeroSettings]:
    """The Xero account codes and tax-rate mapping (staff).

     docs/76 §3.3. ⛔ **This is how VAT is switched on without a deploy** — `CLAUDE.md` §2.35 requires a
    decision to be applied by changing a row, not by changing a comment. The map is seeded to `No VAT`
    for every treatment because Zinn Digital® is not VAT-registered; registering means editing these
    rows, and they can be staged and reviewed before the date they take effect.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | XeroSettings]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | XeroSettings | None:
    """The Xero account codes and tax-rate mapping (staff).

     docs/76 §3.3. ⛔ **This is how VAT is switched on without a deploy** — `CLAUDE.md` §2.35 requires a
    decision to be applied by changing a row, not by changing a comment. The map is seeded to `No VAT`
    for every treatment because Zinn Digital® is not VAT-registered; registering means editing these
    rows, and they can be staged and reviewed before the date they take effect.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | XeroSettings
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
