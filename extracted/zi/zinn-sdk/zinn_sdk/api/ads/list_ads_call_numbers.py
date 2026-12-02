from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_call_number_list import AdsCallNumberList
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/connections/{connection_id}/call-numbers".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdsCallNumberList | Error | None:
    if response.status_code == 200:
        response_200 = AdsCallNumberList.from_dict(response.json())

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
) -> Response[AdsCallNumberList | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdsCallNumberList | Error]:
    """The ad account's Zinn® tracking numbers and their prices (za-160).

     Gated on `ads.view`. Numbers held, ordering or releasing (released and failed ones are left out),
    the per-minute price of a forwarded call, the account's number cap and the `pool_key` the customer's
    site snippet sends (not a secret). The call-tracking rules (60-second minimum, conversion action,
    consent) are the CRM source `telnyx`.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsCallNumberList | Error]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> AdsCallNumberList | Error | None:
    """The ad account's Zinn® tracking numbers and their prices (za-160).

     Gated on `ads.view`. Numbers held, ordering or releasing (released and failed ones are left out),
    the per-minute price of a forwarded call, the account's number cap and the `pool_key` the customer's
    site snippet sends (not a secret). The call-tracking rules (60-second minimum, conversion action,
    consent) are the CRM source `telnyx`.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsCallNumberList | Error
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdsCallNumberList | Error]:
    """The ad account's Zinn® tracking numbers and their prices (za-160).

     Gated on `ads.view`. Numbers held, ordering or releasing (released and failed ones are left out),
    the per-minute price of a forwarded call, the account's number cap and the `pool_key` the customer's
    site snippet sends (not a secret). The call-tracking rules (60-second minimum, conversion action,
    consent) are the CRM source `telnyx`.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsCallNumberList | Error]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> AdsCallNumberList | Error | None:
    """The ad account's Zinn® tracking numbers and their prices (za-160).

     Gated on `ads.view`. Numbers held, ordering or releasing (released and failed ones are left out),
    the per-minute price of a forwarded call, the account's number cap and the `pool_key` the customer's
    site snippet sends (not a secret). The call-tracking rules (60-second minimum, conversion action,
    consent) are the CRM source `telnyx`.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsCallNumberList | Error
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
        )
    ).parsed
