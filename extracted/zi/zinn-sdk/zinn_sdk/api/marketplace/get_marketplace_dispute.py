from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.marketplace_dispute_detail import MarketplaceDisputeDetail
from ...types import UNSET, Response, Unset


def _get_kwargs(
    sale_id: UUID,
    *,
    locale: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["locale"] = locale

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/marketplace/disputes/{sale_id}".format(
            sale_id=quote(str(sale_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MarketplaceDisputeDetail | None:
    if response.status_code == 200:
        response_200 = MarketplaceDisputeDetail.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | MarketplaceDisputeDetail]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    sale_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> Response[Error | MarketplaceDisputeDetail]:
    """One dispute with its evidence — the order, checklist and whole chat (staff).

     docs/82 §4: order messages are evidence in a dispute, so the ORIGINAL bodies are returned, held
    messages included. docs/1067 §5a: everything a party wrote carries its text class and language, with
    a translation into the reading staff member's language (`?locale=`, else the console's `Accept-
    Language`, else English) beside the original. Verbatim text (anchor texts, URLs) is never
    translated.

    Args:
        sale_id (UUID):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceDisputeDetail]
    """

    kwargs = _get_kwargs(
        sale_id=sale_id,
        locale=locale,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    sale_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> Error | MarketplaceDisputeDetail | None:
    """One dispute with its evidence — the order, checklist and whole chat (staff).

     docs/82 §4: order messages are evidence in a dispute, so the ORIGINAL bodies are returned, held
    messages included. docs/1067 §5a: everything a party wrote carries its text class and language, with
    a translation into the reading staff member's language (`?locale=`, else the console's `Accept-
    Language`, else English) beside the original. Verbatim text (anchor texts, URLs) is never
    translated.

    Args:
        sale_id (UUID):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceDisputeDetail
    """

    return sync_detailed(
        sale_id=sale_id,
        client=client,
        locale=locale,
    ).parsed


async def asyncio_detailed(
    sale_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> Response[Error | MarketplaceDisputeDetail]:
    """One dispute with its evidence — the order, checklist and whole chat (staff).

     docs/82 §4: order messages are evidence in a dispute, so the ORIGINAL bodies are returned, held
    messages included. docs/1067 §5a: everything a party wrote carries its text class and language, with
    a translation into the reading staff member's language (`?locale=`, else the console's `Accept-
    Language`, else English) beside the original. Verbatim text (anchor texts, URLs) is never
    translated.

    Args:
        sale_id (UUID):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceDisputeDetail]
    """

    kwargs = _get_kwargs(
        sale_id=sale_id,
        locale=locale,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    sale_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> Error | MarketplaceDisputeDetail | None:
    """One dispute with its evidence — the order, checklist and whole chat (staff).

     docs/82 §4: order messages are evidence in a dispute, so the ORIGINAL bodies are returned, held
    messages included. docs/1067 §5a: everything a party wrote carries its text class and language, with
    a translation into the reading staff member's language (`?locale=`, else the console's `Accept-
    Language`, else English) beside the original. Verbatim text (anchor texts, URLs) is never
    translated.

    Args:
        sale_id (UUID):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceDisputeDetail
    """

    return (
        await asyncio_detailed(
            sale_id=sale_id,
            client=client,
            locale=locale,
        )
    ).parsed
