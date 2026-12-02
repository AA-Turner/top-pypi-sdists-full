from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.submit_store_form_body import SubmitStoreFormBody
from ...models.submit_store_form_response_202 import SubmitStoreFormResponse202
from ...types import Response


def _get_kwargs(
    *,
    body: SubmitStoreFormBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/store-connect/forms",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SubmitStoreFormResponse202 | None:
    if response.status_code == 202:
        response_202 = SubmitStoreFormResponse202.from_dict(response.json())

        return response_202

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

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
) -> Response[Error | SubmitStoreFormResponse202]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SubmitStoreFormBody,
) -> Response[Error | SubmitStoreFormResponse202]:
    """The WordPress plugin posts one visitor's sign-up from the site's server (double opt-in).

     Store token only. The plugin sends it only when the visitor ticked the consent box. The same path as
    the hosted form (F20, docs/1052 §10f): ONE confirmation e-mail goes out and nobody is a contact
    until they click it. No oracle: a new, pending, confirmed, throttled, suppressed or over-allowance
    address all answer `ok`; `closed` is a fact about the form (off, Campaigns not open, or the account
    not in good standing). A form of another org is 404.

    Args:
        body (SubmitStoreFormBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SubmitStoreFormResponse202]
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
    body: SubmitStoreFormBody,
) -> Error | SubmitStoreFormResponse202 | None:
    """The WordPress plugin posts one visitor's sign-up from the site's server (double opt-in).

     Store token only. The plugin sends it only when the visitor ticked the consent box. The same path as
    the hosted form (F20, docs/1052 §10f): ONE confirmation e-mail goes out and nobody is a contact
    until they click it. No oracle: a new, pending, confirmed, throttled, suppressed or over-allowance
    address all answer `ok`; `closed` is a fact about the form (off, Campaigns not open, or the account
    not in good standing). A form of another org is 404.

    Args:
        body (SubmitStoreFormBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SubmitStoreFormResponse202
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SubmitStoreFormBody,
) -> Response[Error | SubmitStoreFormResponse202]:
    """The WordPress plugin posts one visitor's sign-up from the site's server (double opt-in).

     Store token only. The plugin sends it only when the visitor ticked the consent box. The same path as
    the hosted form (F20, docs/1052 §10f): ONE confirmation e-mail goes out and nobody is a contact
    until they click it. No oracle: a new, pending, confirmed, throttled, suppressed or over-allowance
    address all answer `ok`; `closed` is a fact about the form (off, Campaigns not open, or the account
    not in good standing). A form of another org is 404.

    Args:
        body (SubmitStoreFormBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SubmitStoreFormResponse202]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: SubmitStoreFormBody,
) -> Error | SubmitStoreFormResponse202 | None:
    """The WordPress plugin posts one visitor's sign-up from the site's server (double opt-in).

     Store token only. The plugin sends it only when the visitor ticked the consent box. The same path as
    the hosted form (F20, docs/1052 §10f): ONE confirmation e-mail goes out and nobody is a contact
    until they click it. No oracle: a new, pending, confirmed, throttled, suppressed or over-allowance
    address all answer `ok`; `closed` is a fact about the form (off, Campaigns not open, or the account
    not in good standing). A form of another org is 404.

    Args:
        body (SubmitStoreFormBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SubmitStoreFormResponse202
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
