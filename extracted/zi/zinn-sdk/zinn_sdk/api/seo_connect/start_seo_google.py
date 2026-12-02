from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.start_seo_google_body import StartSeoGoogleBody
from ...models.start_seo_google_response_201 import StartSeoGoogleResponse201
from ...types import Response


def _get_kwargs(
    *,
    body: StartSeoGoogleBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/seo-connection/google",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | StartSeoGoogleResponse201 | None:
    if response.status_code == 201:
        response_201 = StartSeoGoogleResponse201.from_dict(response.json())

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


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | StartSeoGoogleResponse201]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
    body: StartSeoGoogleBody,
) -> Response[Error | StartSeoGoogleResponse201]:
    """Start "Connect Google" — Google's consent page for this site.

     Answers Google's consent URL for the one Zinn® Google app; the plugin opens it in a new tab. Search
    Console is always asked for; `features` adds `analytics`, `business` and `indexing`. Earlier grants
    are kept (incremental consent). Google returns the browser to `completeSeoGoogle`, which sends it
    back to `return_url` — an address on the connected site only — with
    `zseo_google=connected|cancelled|scope|failed`. Needs `seo.run`.

    Args:
        body (StartSeoGoogleBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StartSeoGoogleResponse201]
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
    client: AuthenticatedClient,
    body: StartSeoGoogleBody,
) -> Error | StartSeoGoogleResponse201 | None:
    """Start "Connect Google" — Google's consent page for this site.

     Answers Google's consent URL for the one Zinn® Google app; the plugin opens it in a new tab. Search
    Console is always asked for; `features` adds `analytics`, `business` and `indexing`. Earlier grants
    are kept (incremental consent). Google returns the browser to `completeSeoGoogle`, which sends it
    back to `return_url` — an address on the connected site only — with
    `zseo_google=connected|cancelled|scope|failed`. Needs `seo.run`.

    Args:
        body (StartSeoGoogleBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StartSeoGoogleResponse201
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    body: StartSeoGoogleBody,
) -> Response[Error | StartSeoGoogleResponse201]:
    """Start "Connect Google" — Google's consent page for this site.

     Answers Google's consent URL for the one Zinn® Google app; the plugin opens it in a new tab. Search
    Console is always asked for; `features` adds `analytics`, `business` and `indexing`. Earlier grants
    are kept (incremental consent). Google returns the browser to `completeSeoGoogle`, which sends it
    back to `return_url` — an address on the connected site only — with
    `zseo_google=connected|cancelled|scope|failed`. Needs `seo.run`.

    Args:
        body (StartSeoGoogleBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StartSeoGoogleResponse201]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient,
    body: StartSeoGoogleBody,
) -> Error | StartSeoGoogleResponse201 | None:
    """Start "Connect Google" — Google's consent page for this site.

     Answers Google's consent URL for the one Zinn® Google app; the plugin opens it in a new tab. Search
    Console is always asked for; `features` adds `analytics`, `business` and `indexing`. Earlier grants
    are kept (incremental consent). Google returns the browser to `completeSeoGoogle`, which sends it
    back to `return_url` — an address on the connected site only — with
    `zseo_google=connected|cancelled|scope|failed`. Needs `seo.run`.

    Args:
        body (StartSeoGoogleBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StartSeoGoogleResponse201
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
