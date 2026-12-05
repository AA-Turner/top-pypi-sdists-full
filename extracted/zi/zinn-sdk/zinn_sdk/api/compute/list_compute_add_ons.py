from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_compute_add_ons_response_200 import ListComputeAddOnsResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    currency: str | Unset = "USD",
    target: str | Unset = "own_cloud",
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["currency"] = currency

    params["target"] = target

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/compute/add-ons",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListComputeAddOnsResponse200 | None:
    if response.status_code == 200:
        response_200 = ListComputeAddOnsResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ListComputeAddOnsResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    currency: str | Unset = "USD",
    target: str | Unset = "own_cloud",
) -> Response[Error | ListComputeAddOnsResponse200]:
    """What can be bought to run ON a Zinn® Private Cloud machine.

     The add-on catalogue — bare, CloudLinux, Plesk, and the managed service — priced in the currency
    asked for and filtered to what is actually in stock.

    ⭐ These are the decisions took on 2026-08-15 (D1–D5), expressed as rows a customer can buy. They are
    **orthogonal to the machine size**: a customer picks a size *and* an add-on, and the two multiply
    rather than choosing between each other. What the API calls a `ComputeTier` elsewhere is the SIZE;
    this is the software.

    ⛔ **An empty list is the correct answer on the resold range**, not an error. There the supplier
    installs its own managed image and exposes no `user_data` seam, so there is no add-on question to
    answer — and rendering a picker with one disabled option would imply the others are coming. On a
    range we build that is not Zinn® Cloud (`aws_cloud`, `gcp_cloud`) the list holds the `managed` row
    (Server Care, owner 2026-11-22), `bare` and the software licences we can deliver there (KernelCare,
    CloudLinux, LiteSpeed Enterprise, Plesk; P3-010): we build the machine, so add-ons install at build
    or over SSH exactly as on Zinn® Cloud, and the machine keeps a fixed address for licences bound to
    it.

    ⛔ **A row absent from this list in one currency is not sold in that currency**, never converted at
    today's rate: a machine and the add-on beside it must not be quoted from two different sources, or
    the same basket costs two different amounts on two days. Requires `sites.view`.

    Args:
        currency (str | Unset):  Default: 'USD'.
        target (str | Unset):  Default: 'own_cloud'.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListComputeAddOnsResponse200]
    """

    kwargs = _get_kwargs(
        currency=currency,
        target=target,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    currency: str | Unset = "USD",
    target: str | Unset = "own_cloud",
) -> Error | ListComputeAddOnsResponse200 | None:
    """What can be bought to run ON a Zinn® Private Cloud machine.

     The add-on catalogue — bare, CloudLinux, Plesk, and the managed service — priced in the currency
    asked for and filtered to what is actually in stock.

    ⭐ These are the decisions took on 2026-08-15 (D1–D5), expressed as rows a customer can buy. They are
    **orthogonal to the machine size**: a customer picks a size *and* an add-on, and the two multiply
    rather than choosing between each other. What the API calls a `ComputeTier` elsewhere is the SIZE;
    this is the software.

    ⛔ **An empty list is the correct answer on the resold range**, not an error. There the supplier
    installs its own managed image and exposes no `user_data` seam, so there is no add-on question to
    answer — and rendering a picker with one disabled option would imply the others are coming. On a
    range we build that is not Zinn® Cloud (`aws_cloud`, `gcp_cloud`) the list holds the `managed` row
    (Server Care, owner 2026-11-22), `bare` and the software licences we can deliver there (KernelCare,
    CloudLinux, LiteSpeed Enterprise, Plesk; P3-010): we build the machine, so add-ons install at build
    or over SSH exactly as on Zinn® Cloud, and the machine keeps a fixed address for licences bound to
    it.

    ⛔ **A row absent from this list in one currency is not sold in that currency**, never converted at
    today's rate: a machine and the add-on beside it must not be quoted from two different sources, or
    the same basket costs two different amounts on two days. Requires `sites.view`.

    Args:
        currency (str | Unset):  Default: 'USD'.
        target (str | Unset):  Default: 'own_cloud'.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListComputeAddOnsResponse200
    """

    return sync_detailed(
        client=client,
        currency=currency,
        target=target,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    currency: str | Unset = "USD",
    target: str | Unset = "own_cloud",
) -> Response[Error | ListComputeAddOnsResponse200]:
    """What can be bought to run ON a Zinn® Private Cloud machine.

     The add-on catalogue — bare, CloudLinux, Plesk, and the managed service — priced in the currency
    asked for and filtered to what is actually in stock.

    ⭐ These are the decisions took on 2026-08-15 (D1–D5), expressed as rows a customer can buy. They are
    **orthogonal to the machine size**: a customer picks a size *and* an add-on, and the two multiply
    rather than choosing between each other. What the API calls a `ComputeTier` elsewhere is the SIZE;
    this is the software.

    ⛔ **An empty list is the correct answer on the resold range**, not an error. There the supplier
    installs its own managed image and exposes no `user_data` seam, so there is no add-on question to
    answer — and rendering a picker with one disabled option would imply the others are coming. On a
    range we build that is not Zinn® Cloud (`aws_cloud`, `gcp_cloud`) the list holds the `managed` row
    (Server Care, owner 2026-11-22), `bare` and the software licences we can deliver there (KernelCare,
    CloudLinux, LiteSpeed Enterprise, Plesk; P3-010): we build the machine, so add-ons install at build
    or over SSH exactly as on Zinn® Cloud, and the machine keeps a fixed address for licences bound to
    it.

    ⛔ **A row absent from this list in one currency is not sold in that currency**, never converted at
    today's rate: a machine and the add-on beside it must not be quoted from two different sources, or
    the same basket costs two different amounts on two days. Requires `sites.view`.

    Args:
        currency (str | Unset):  Default: 'USD'.
        target (str | Unset):  Default: 'own_cloud'.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListComputeAddOnsResponse200]
    """

    kwargs = _get_kwargs(
        currency=currency,
        target=target,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    currency: str | Unset = "USD",
    target: str | Unset = "own_cloud",
) -> Error | ListComputeAddOnsResponse200 | None:
    """What can be bought to run ON a Zinn® Private Cloud machine.

     The add-on catalogue — bare, CloudLinux, Plesk, and the managed service — priced in the currency
    asked for and filtered to what is actually in stock.

    ⭐ These are the decisions took on 2026-08-15 (D1–D5), expressed as rows a customer can buy. They are
    **orthogonal to the machine size**: a customer picks a size *and* an add-on, and the two multiply
    rather than choosing between each other. What the API calls a `ComputeTier` elsewhere is the SIZE;
    this is the software.

    ⛔ **An empty list is the correct answer on the resold range**, not an error. There the supplier
    installs its own managed image and exposes no `user_data` seam, so there is no add-on question to
    answer — and rendering a picker with one disabled option would imply the others are coming. On a
    range we build that is not Zinn® Cloud (`aws_cloud`, `gcp_cloud`) the list holds the `managed` row
    (Server Care, owner 2026-11-22), `bare` and the software licences we can deliver there (KernelCare,
    CloudLinux, LiteSpeed Enterprise, Plesk; P3-010): we build the machine, so add-ons install at build
    or over SSH exactly as on Zinn® Cloud, and the machine keeps a fixed address for licences bound to
    it.

    ⛔ **A row absent from this list in one currency is not sold in that currency**, never converted at
    today's rate: a machine and the add-on beside it must not be quoted from two different sources, or
    the same basket costs two different amounts on two days. Requires `sites.view`.

    Args:
        currency (str | Unset):  Default: 'USD'.
        target (str | Unset):  Default: 'own_cloud'.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListComputeAddOnsResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            currency=currency,
            target=target,
        )
    ).parsed
