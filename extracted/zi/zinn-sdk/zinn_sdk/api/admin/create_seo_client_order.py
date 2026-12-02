from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.seo_client_detail import SeoClientDetail
from ...models.seo_client_order_input import SeoClientOrderInput
from ...types import Response


def _get_kwargs(
    *,
    body: SeoClientOrderInput,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/seo-clients",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SeoClientDetail | None:
    if response.status_code == 201:
        response_201 = SeoClientDetail.from_dict(response.json())

        return response_201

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
) -> Response[Error | SeoClientDetail]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SeoClientOrderInput,
) -> Response[Error | SeoClientDetail]:
    """Take a manual order — the client, month 1's payment request and the baseline.

     **Staff only** (`seo.clients.manage`). Creates the engagement and month 1 atomically and queues the
    one-off baseline. Records the order; moves no money and calls no paid supplier. Over the keyword
    allowance is refused unless `allowance_override` is set.

    Args:
        body (SeoClientOrderInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoClientDetail]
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
    body: SeoClientOrderInput,
) -> Error | SeoClientDetail | None:
    """Take a manual order — the client, month 1's payment request and the baseline.

     **Staff only** (`seo.clients.manage`). Creates the engagement and month 1 atomically and queues the
    one-off baseline. Records the order; moves no money and calls no paid supplier. Over the keyword
    allowance is refused unless `allowance_override` is set.

    Args:
        body (SeoClientOrderInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoClientDetail
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SeoClientOrderInput,
) -> Response[Error | SeoClientDetail]:
    """Take a manual order — the client, month 1's payment request and the baseline.

     **Staff only** (`seo.clients.manage`). Creates the engagement and month 1 atomically and queues the
    one-off baseline. Records the order; moves no money and calls no paid supplier. Over the keyword
    allowance is refused unless `allowance_override` is set.

    Args:
        body (SeoClientOrderInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoClientDetail]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: SeoClientOrderInput,
) -> Error | SeoClientDetail | None:
    """Take a manual order — the client, month 1's payment request and the baseline.

     **Staff only** (`seo.clients.manage`). Creates the engagement and month 1 atomically and queues the
    one-off baseline. Records the order; moves no money and calls no paid supplier. Over the keyword
    allowance is refused unless `allowance_override` is set.

    Args:
        body (SeoClientOrderInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoClientDetail
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
