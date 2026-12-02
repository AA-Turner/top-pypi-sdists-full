from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.ide_assist_credit import IdeAssistCredit
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/ide-assist/credit".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | IdeAssistCredit | None:
    if response.status_code == 200:
        response_200 = IdeAssistCredit.from_dict(response.json())

        return response_200

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | IdeAssistCredit]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | IdeAssistCredit]:
    """What the site's web editor shows beside its assistant.

     The AI balance for the organisation that owns this site, and where its owner tops it up. The editor
    paints this when the assistant panel opens; every chat turn carries the same object back afterwards,
    so the number the customer sees is the one after their own question rather than one call behind it.

    **`spendable_micros` is the figure to render, not `balance_micros`.** They differ by whatever is
    left of today's included allowance, and an organisation with a zero balance and an unspent allowance
    can still ask the assistant anything it likes.

    This never refuses for lack of credit: the customer who has run out is precisely the one who needs
    this screen and its `top_up_url`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | IdeAssistCredit]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | IdeAssistCredit | None:
    """What the site's web editor shows beside its assistant.

     The AI balance for the organisation that owns this site, and where its owner tops it up. The editor
    paints this when the assistant panel opens; every chat turn carries the same object back afterwards,
    so the number the customer sees is the one after their own question rather than one call behind it.

    **`spendable_micros` is the figure to render, not `balance_micros`.** They differ by whatever is
    left of today's included allowance, and an organisation with a zero balance and an unspent allowance
    can still ask the assistant anything it likes.

    This never refuses for lack of credit: the customer who has run out is precisely the one who needs
    this screen and its `top_up_url`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | IdeAssistCredit
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | IdeAssistCredit]:
    """What the site's web editor shows beside its assistant.

     The AI balance for the organisation that owns this site, and where its owner tops it up. The editor
    paints this when the assistant panel opens; every chat turn carries the same object back afterwards,
    so the number the customer sees is the one after their own question rather than one call behind it.

    **`spendable_micros` is the figure to render, not `balance_micros`.** They differ by whatever is
    left of today's included allowance, and an organisation with a zero balance and an unspent allowance
    can still ask the assistant anything it likes.

    This never refuses for lack of credit: the customer who has run out is precisely the one who needs
    this screen and its `top_up_url`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | IdeAssistCredit]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | IdeAssistCredit | None:
    """What the site's web editor shows beside its assistant.

     The AI balance for the organisation that owns this site, and where its owner tops it up. The editor
    paints this when the assistant panel opens; every chat turn carries the same object back afterwards,
    so the number the customer sees is the one after their own question rather than one call behind it.

    **`spendable_micros` is the figure to render, not `balance_micros`.** They differ by whatever is
    left of today's included allowance, and an organisation with a zero balance and an unspent allowance
    can still ask the assistant anything it likes.

    This never refuses for lack of credit: the customer who has run out is precisely the one who needs
    this screen and its `top_up_url`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | IdeAssistCredit
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
