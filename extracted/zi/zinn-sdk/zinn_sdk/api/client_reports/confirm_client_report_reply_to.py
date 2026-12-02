from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.client_report_brand import ClientReportBrand
from ...models.confirm_client_report_reply_to_body import ConfirmClientReportReplyToBody
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    brand_id: UUID,
    *,
    body: ConfirmClientReportReplyToBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/client-reports/brands/{brand_id}/reply-to/confirm".format(
            brand_id=quote(str(brand_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ClientReportBrand | Error | None:
    if response.status_code == 200:
        response_200 = ClientReportBrand.from_dict(response.json())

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
) -> Response[ClientReportBrand | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    brand_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ConfirmClientReportReplyToBody,
) -> Response[ClientReportBrand | Error]:
    """Confirm the reply-to address with the code it received.

     A wrong or expired (24 h) code changes nothing. Requires `sites.create`.

    Args:
        brand_id (UUID):
        body (ConfirmClientReportReplyToBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ClientReportBrand | Error]
    """

    kwargs = _get_kwargs(
        brand_id=brand_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    brand_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ConfirmClientReportReplyToBody,
) -> ClientReportBrand | Error | None:
    """Confirm the reply-to address with the code it received.

     A wrong or expired (24 h) code changes nothing. Requires `sites.create`.

    Args:
        brand_id (UUID):
        body (ConfirmClientReportReplyToBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ClientReportBrand | Error
    """

    return sync_detailed(
        brand_id=brand_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    brand_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ConfirmClientReportReplyToBody,
) -> Response[ClientReportBrand | Error]:
    """Confirm the reply-to address with the code it received.

     A wrong or expired (24 h) code changes nothing. Requires `sites.create`.

    Args:
        brand_id (UUID):
        body (ConfirmClientReportReplyToBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ClientReportBrand | Error]
    """

    kwargs = _get_kwargs(
        brand_id=brand_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    brand_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ConfirmClientReportReplyToBody,
) -> ClientReportBrand | Error | None:
    """Confirm the reply-to address with the code it received.

     A wrong or expired (24 h) code changes nothing. Requires `sites.create`.

    Args:
        brand_id (UUID):
        body (ConfirmClientReportReplyToBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ClientReportBrand | Error
    """

    return (
        await asyncio_detailed(
            brand_id=brand_id,
            client=client,
            body=body,
        )
    ).parsed
