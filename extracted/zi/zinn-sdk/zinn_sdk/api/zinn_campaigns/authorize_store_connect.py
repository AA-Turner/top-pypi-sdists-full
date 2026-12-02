from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.authorize_store_connect_body import AuthorizeStoreConnectBody
from ...models.error import Error
from ...models.store_connect_authorized import StoreConnectAuthorized
from ...types import Response


def _get_kwargs(
    *,
    body: AuthorizeStoreConnectBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/store-connect/authorize",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | StoreConnectAuthorized | None:
    if response.status_code == 201:
        response_201 = StoreConnectAuthorized.from_dict(response.json())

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
) -> Response[Error | StoreConnectAuthorized]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AuthorizeStoreConnectBody,
) -> Response[Error | StoreConnectAuthorized]:
    """A member approves a store's Zinn® Order Updates connection (the consent screen's Allow).

     docs/1297 §5. Needs `email_marketing.manage` in `org_id` (or the only org the member manages). Keeps
    a single-use grant for ten minutes holding the SHA-256 of a one-time `code` and the plugin's PKCE
    `code_challenge` (S256 only). ⛔ `return_url` must be the SAME ORIGIN as `site_url`; the dashboard
    sends the browser to `redirect_to` with `code` and the plugin's `state`. Audit action
    `store_connect.authorized`.

    Args:
        body (AuthorizeStoreConnectBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StoreConnectAuthorized]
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
    body: AuthorizeStoreConnectBody,
) -> Error | StoreConnectAuthorized | None:
    """A member approves a store's Zinn® Order Updates connection (the consent screen's Allow).

     docs/1297 §5. Needs `email_marketing.manage` in `org_id` (or the only org the member manages). Keeps
    a single-use grant for ten minutes holding the SHA-256 of a one-time `code` and the plugin's PKCE
    `code_challenge` (S256 only). ⛔ `return_url` must be the SAME ORIGIN as `site_url`; the dashboard
    sends the browser to `redirect_to` with `code` and the plugin's `state`. Audit action
    `store_connect.authorized`.

    Args:
        body (AuthorizeStoreConnectBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StoreConnectAuthorized
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AuthorizeStoreConnectBody,
) -> Response[Error | StoreConnectAuthorized]:
    """A member approves a store's Zinn® Order Updates connection (the consent screen's Allow).

     docs/1297 §5. Needs `email_marketing.manage` in `org_id` (or the only org the member manages). Keeps
    a single-use grant for ten minutes holding the SHA-256 of a one-time `code` and the plugin's PKCE
    `code_challenge` (S256 only). ⛔ `return_url` must be the SAME ORIGIN as `site_url`; the dashboard
    sends the browser to `redirect_to` with `code` and the plugin's `state`. Audit action
    `store_connect.authorized`.

    Args:
        body (AuthorizeStoreConnectBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StoreConnectAuthorized]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: AuthorizeStoreConnectBody,
) -> Error | StoreConnectAuthorized | None:
    """A member approves a store's Zinn® Order Updates connection (the consent screen's Allow).

     docs/1297 §5. Needs `email_marketing.manage` in `org_id` (or the only org the member manages). Keeps
    a single-use grant for ten minutes holding the SHA-256 of a one-time `code` and the plugin's PKCE
    `code_challenge` (S256 only). ⛔ `return_url` must be the SAME ORIGIN as `site_url`; the dashboard
    sends the browser to `redirect_to` with `code` and the plugin's `state`. Audit action
    `store_connect.authorized`.

    Args:
        body (AuthorizeStoreConnectBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StoreConnectAuthorized
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
