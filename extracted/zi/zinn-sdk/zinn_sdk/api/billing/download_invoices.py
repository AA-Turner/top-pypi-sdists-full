from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    ids: str,
    locale: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["ids"] = ids

    params["locale"] = locale

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/invoices/download",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | None:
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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    ids: str,
    locale: str | Unset = UNSET,
) -> Response[Error]:
    """Download several invoices or credit notes as one zip of PDFs.

     ANS-068. Each document in the zip is the same file `getInvoiceDocument` serves, in the same language
    (`?locale=` or the account's own, bounded per document's organisation). At most 25 documents per
    request: the dashboard splits a larger selection into several requests, one zip each. ⛔ All or
    nothing on scope: one id the caller cannot read is a `404` for the whole request, so the endpoint is
    never an existence oracle.

    Args:
        ids (str):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error]
    """

    kwargs = _get_kwargs(
        ids=ids,
        locale=locale,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    ids: str,
    locale: str | Unset = UNSET,
) -> Error | None:
    """Download several invoices or credit notes as one zip of PDFs.

     ANS-068. Each document in the zip is the same file `getInvoiceDocument` serves, in the same language
    (`?locale=` or the account's own, bounded per document's organisation). At most 25 documents per
    request: the dashboard splits a larger selection into several requests, one zip each. ⛔ All or
    nothing on scope: one id the caller cannot read is a `404` for the whole request, so the endpoint is
    never an existence oracle.

    Args:
        ids (str):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error
    """

    return sync_detailed(
        client=client,
        ids=ids,
        locale=locale,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    ids: str,
    locale: str | Unset = UNSET,
) -> Response[Error]:
    """Download several invoices or credit notes as one zip of PDFs.

     ANS-068. Each document in the zip is the same file `getInvoiceDocument` serves, in the same language
    (`?locale=` or the account's own, bounded per document's organisation). At most 25 documents per
    request: the dashboard splits a larger selection into several requests, one zip each. ⛔ All or
    nothing on scope: one id the caller cannot read is a `404` for the whole request, so the endpoint is
    never an existence oracle.

    Args:
        ids (str):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error]
    """

    kwargs = _get_kwargs(
        ids=ids,
        locale=locale,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    ids: str,
    locale: str | Unset = UNSET,
) -> Error | None:
    """Download several invoices or credit notes as one zip of PDFs.

     ANS-068. Each document in the zip is the same file `getInvoiceDocument` serves, in the same language
    (`?locale=` or the account's own, bounded per document's organisation). At most 25 documents per
    request: the dashboard splits a larger selection into several requests, one zip each. ⛔ All or
    nothing on scope: one id the caller cannot read is a `404` for the whole request, so the endpoint is
    never an existence oracle.

    Args:
        ids (str):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error
    """

    return (
        await asyncio_detailed(
            client=client,
            ids=ids,
            locale=locale,
        )
    ).parsed
