from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.confirm_seo_google_body import ConfirmSeoGoogleBody
from ...types import Response


def _get_kwargs(
    *,
    body: ConfirmSeoGoogleBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/seo-connection/google/confirm",
    }

    _kwargs["data"] = body.to_dict()
    headers["Content-Type"] = "application/x-www-form-urlencoded"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> str | None:
    if response.status_code == 200:
        response_200 = response.text
        return response_200

    if response.status_code == 410:
        response_410 = response.text
        return response_410

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[str]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ConfirmSeoGoogleBody,
) -> Response[str]:
    """The person's yes or no on the page `completeSeoGoogle` shows.

     Anonymous: posted by that page's own form. The ticket is signed, lives five minutes and works once.
    Only `answer=yes` stores the grant in Vault. The page that follows goes back to the WordPress page
    the consent started from, with `zseo_google=connected|cancelled|scope|failed`. If the start carried
    a `finish_hash`, a yes stores nothing: the way back carries `zseo_google=finish` and a `zseo_ticket`
    for `finishSeoGoogle`.

    Args:
        body (ConfirmSeoGoogleBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[str]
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
    body: ConfirmSeoGoogleBody,
) -> str | None:
    """The person's yes or no on the page `completeSeoGoogle` shows.

     Anonymous: posted by that page's own form. The ticket is signed, lives five minutes and works once.
    Only `answer=yes` stores the grant in Vault. The page that follows goes back to the WordPress page
    the consent started from, with `zseo_google=connected|cancelled|scope|failed`. If the start carried
    a `finish_hash`, a yes stores nothing: the way back carries `zseo_google=finish` and a `zseo_ticket`
    for `finishSeoGoogle`.

    Args:
        body (ConfirmSeoGoogleBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        str
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ConfirmSeoGoogleBody,
) -> Response[str]:
    """The person's yes or no on the page `completeSeoGoogle` shows.

     Anonymous: posted by that page's own form. The ticket is signed, lives five minutes and works once.
    Only `answer=yes` stores the grant in Vault. The page that follows goes back to the WordPress page
    the consent started from, with `zseo_google=connected|cancelled|scope|failed`. If the start carried
    a `finish_hash`, a yes stores nothing: the way back carries `zseo_google=finish` and a `zseo_ticket`
    for `finishSeoGoogle`.

    Args:
        body (ConfirmSeoGoogleBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[str]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: ConfirmSeoGoogleBody,
) -> str | None:
    """The person's yes or no on the page `completeSeoGoogle` shows.

     Anonymous: posted by that page's own form. The ticket is signed, lives five minutes and works once.
    Only `answer=yes` stores the grant in Vault. The page that follows goes back to the WordPress page
    the consent started from, with `zseo_google=connected|cancelled|scope|failed`. If the start carried
    a `finish_hash`, a yes stores nothing: the way back carries `zseo_google=finish` and a `zseo_ticket`
    for `finishSeoGoogle`.

    Args:
        body (ConfirmSeoGoogleBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        str
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
