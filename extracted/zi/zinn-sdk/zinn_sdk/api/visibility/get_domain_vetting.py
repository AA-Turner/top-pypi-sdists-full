from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.domain_vetting import DomainVetting
from ...models.error import Error
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/domain-vetting",
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> DomainVetting | Error | None:
    if response.status_code == 200:
        response_200 = DomainVetting.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[DomainVetting | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[DomainVetting | Error]:
    """Domain vetting — credits held, the packs, the markets and recent reports.

     Everything the domain vetting screen needs in one read: how many report credits the organisation
    holds (`unlimited` for our own organisation), the one-off packs that sell them (`domain_vetting_1`,
    `_10`, `_50` — priced on the add-ons catalogue), the search markets a report can be read for, how
    many days a re-vet of the same domain is free (`reuse_days`), the most recent reports and the most
    recent credit movements.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DomainVetting | Error]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> DomainVetting | Error | None:
    """Domain vetting — credits held, the packs, the markets and recent reports.

     Everything the domain vetting screen needs in one read: how many report credits the organisation
    holds (`unlimited` for our own organisation), the one-off packs that sell them (`domain_vetting_1`,
    `_10`, `_50` — priced on the add-ons catalogue), the search markets a report can be read for, how
    many days a re-vet of the same domain is free (`reuse_days`), the most recent reports and the most
    recent credit movements.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DomainVetting | Error
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[DomainVetting | Error]:
    """Domain vetting — credits held, the packs, the markets and recent reports.

     Everything the domain vetting screen needs in one read: how many report credits the organisation
    holds (`unlimited` for our own organisation), the one-off packs that sell them (`domain_vetting_1`,
    `_10`, `_50` — priced on the add-ons catalogue), the search markets a report can be read for, how
    many days a re-vet of the same domain is free (`reuse_days`), the most recent reports and the most
    recent credit movements.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DomainVetting | Error]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> DomainVetting | Error | None:
    """Domain vetting — credits held, the packs, the markets and recent reports.

     Everything the domain vetting screen needs in one read: how many report credits the organisation
    holds (`unlimited` for our own organisation), the one-off packs that sell them (`domain_vetting_1`,
    `_10`, `_50` — priced on the add-ons catalogue), the search markets a report can be read for, how
    many days a re-vet of the same domain is free (`reuse_days`), the most recent reports and the most
    recent credit movements.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DomainVetting | Error
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
