from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.payment_provider import PaymentProvider
from ...models.payment_provider_code import PaymentProviderCode
from ...models.payment_provider_mode import PaymentProviderMode
from ...types import UNSET, Response, Unset


def _get_kwargs(
    code: PaymentProviderCode,
    *,
    mode: PaymentProviderMode | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_mode: str | Unset = UNSET
    if not isinstance(mode, Unset):
        json_mode = mode.value

    params["mode"] = json_mode

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/payment-providers/{code}".format(
            code=quote(str(code), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PaymentProvider | None:
    if response.status_code == 200:
        response_200 = PaymentProvider.from_dict(response.json())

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

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | PaymentProvider]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    code: PaymentProviderCode,
    *,
    client: AuthenticatedClient | Client,
    mode: PaymentProviderMode | Unset = UNSET,
) -> Response[Error | PaymentProvider]:
    """One gateway's configuration, in one mode (staff).

    Args:
        code (PaymentProviderCode): A gateway the platform can be configured with (docs/36 §1).
        mode (PaymentProviderMode | Unset): Which credential set. Both are stored per provider;
            exactly one is enabled, and that is the one that charges money.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PaymentProvider]
    """

    kwargs = _get_kwargs(
        code=code,
        mode=mode,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    code: PaymentProviderCode,
    *,
    client: AuthenticatedClient | Client,
    mode: PaymentProviderMode | Unset = UNSET,
) -> Error | PaymentProvider | None:
    """One gateway's configuration, in one mode (staff).

    Args:
        code (PaymentProviderCode): A gateway the platform can be configured with (docs/36 §1).
        mode (PaymentProviderMode | Unset): Which credential set. Both are stored per provider;
            exactly one is enabled, and that is the one that charges money.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PaymentProvider
    """

    return sync_detailed(
        code=code,
        client=client,
        mode=mode,
    ).parsed


async def asyncio_detailed(
    code: PaymentProviderCode,
    *,
    client: AuthenticatedClient | Client,
    mode: PaymentProviderMode | Unset = UNSET,
) -> Response[Error | PaymentProvider]:
    """One gateway's configuration, in one mode (staff).

    Args:
        code (PaymentProviderCode): A gateway the platform can be configured with (docs/36 §1).
        mode (PaymentProviderMode | Unset): Which credential set. Both are stored per provider;
            exactly one is enabled, and that is the one that charges money.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PaymentProvider]
    """

    kwargs = _get_kwargs(
        code=code,
        mode=mode,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    code: PaymentProviderCode,
    *,
    client: AuthenticatedClient | Client,
    mode: PaymentProviderMode | Unset = UNSET,
) -> Error | PaymentProvider | None:
    """One gateway's configuration, in one mode (staff).

    Args:
        code (PaymentProviderCode): A gateway the platform can be configured with (docs/36 §1).
        mode (PaymentProviderMode | Unset): Which credential set. Both are stored per provider;
            exactly one is enabled, and that is the one that charges money.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PaymentProvider
    """

    return (
        await asyncio_detailed(
            code=code,
            client=client,
            mode=mode,
        )
    ).parsed
