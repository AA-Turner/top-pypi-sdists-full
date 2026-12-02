from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.compute_spend_cap import ComputeSpendCap
from ...models.error import Error
from ...models.set_compute_spend_cap_request import SetComputeSpendCapRequest
from ...types import Response


def _get_kwargs(
    *,
    body: SetComputeSpendCapRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/compute/spend-cap",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ComputeSpendCap | Error | None:
    if response.status_code == 200:
        response_200 = ComputeSpendCap.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ComputeSpendCap | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SetComputeSpendCapRequest,
) -> Response[ComputeSpendCap | Error]:
    """Set or clear the organisation's monthly limit on metered compute.

     When this month's usage (pay-by-the-hour hours plus traffic over any server's allowance) reaches the
    limit, the organisation's pay-by-the-hour machines are stopped within the hour (a warning is sent at
    80 % and at 100 %), and they start again within the hour of the limit being raised or the month
    turning. ⛔ A stopped machine still exists and is still rated by the hour; deleting it is what stops
    the billing.

    Args:
        body (SetComputeSpendCapRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeSpendCap | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: SetComputeSpendCapRequest,
) -> ComputeSpendCap | Error | None:
    """Set or clear the organisation's monthly limit on metered compute.

     When this month's usage (pay-by-the-hour hours plus traffic over any server's allowance) reaches the
    limit, the organisation's pay-by-the-hour machines are stopped within the hour (a warning is sent at
    80 % and at 100 %), and they start again within the hour of the limit being raised or the month
    turning. ⛔ A stopped machine still exists and is still rated by the hour; deleting it is what stops
    the billing.

    Args:
        body (SetComputeSpendCapRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeSpendCap | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SetComputeSpendCapRequest,
) -> Response[ComputeSpendCap | Error]:
    """Set or clear the organisation's monthly limit on metered compute.

     When this month's usage (pay-by-the-hour hours plus traffic over any server's allowance) reaches the
    limit, the organisation's pay-by-the-hour machines are stopped within the hour (a warning is sent at
    80 % and at 100 %), and they start again within the hour of the limit being raised or the month
    turning. ⛔ A stopped machine still exists and is still rated by the hour; deleting it is what stops
    the billing.

    Args:
        body (SetComputeSpendCapRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeSpendCap | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: SetComputeSpendCapRequest,
) -> ComputeSpendCap | Error | None:
    """Set or clear the organisation's monthly limit on metered compute.

     When this month's usage (pay-by-the-hour hours plus traffic over any server's allowance) reaches the
    limit, the organisation's pay-by-the-hour machines are stopped within the hour (a warning is sent at
    80 % and at 100 %), and they start again within the hour of the limit being raised or the month
    turning. ⛔ A stopped machine still exists and is still rated by the hour; deleting it is what stops
    the billing.

    Args:
        body (SetComputeSpendCapRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeSpendCap | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
