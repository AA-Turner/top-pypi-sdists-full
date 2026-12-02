from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.seo_guard import SeoGuard
from ...models.seo_guard_input import SeoGuardInput
from ...types import Response


def _get_kwargs(
    *,
    body: SeoGuardInput,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/seo-connection/guard",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SeoGuard | None:
    if response.status_code == 200:
        response_200 = SeoGuard.from_dict(response.json())

        return response_200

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | SeoGuard]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
    body: SeoGuardInput,
) -> Response[Error | SeoGuard]:
    """Change SEO Guard for this site.

     Any of: switch it on or off, set the key pages (on this site only, at most 20), send the Pro licence
    (checked with Freemius — the plan is never taken from the site; a confirmed licence holds the
    15-minute cadence for 8 days and is re-sent by the plugin), accept the current canonical addresses
    as the new normal (`rebaseline`), or ask for a check at the next sweep (`check_now`). Audited. Needs
    `seo.run`.

    Args:
        body (SeoGuardInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoGuard]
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
    body: SeoGuardInput,
) -> Error | SeoGuard | None:
    """Change SEO Guard for this site.

     Any of: switch it on or off, set the key pages (on this site only, at most 20), send the Pro licence
    (checked with Freemius — the plan is never taken from the site; a confirmed licence holds the
    15-minute cadence for 8 days and is re-sent by the plugin), accept the current canonical addresses
    as the new normal (`rebaseline`), or ask for a check at the next sweep (`check_now`). Audited. Needs
    `seo.run`.

    Args:
        body (SeoGuardInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoGuard
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    body: SeoGuardInput,
) -> Response[Error | SeoGuard]:
    """Change SEO Guard for this site.

     Any of: switch it on or off, set the key pages (on this site only, at most 20), send the Pro licence
    (checked with Freemius — the plan is never taken from the site; a confirmed licence holds the
    15-minute cadence for 8 days and is re-sent by the plugin), accept the current canonical addresses
    as the new normal (`rebaseline`), or ask for a check at the next sweep (`check_now`). Audited. Needs
    `seo.run`.

    Args:
        body (SeoGuardInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoGuard]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient,
    body: SeoGuardInput,
) -> Error | SeoGuard | None:
    """Change SEO Guard for this site.

     Any of: switch it on or off, set the key pages (on this site only, at most 20), send the Pro licence
    (checked with Freemius — the plan is never taken from the site; a confirmed licence holds the
    15-minute cadence for 8 days and is re-sent by the plugin), accept the current canonical addresses
    as the new normal (`rebaseline`), or ask for a check at the next sweep (`check_now`). Audited. Needs
    `seo.run`.

    Args:
        body (SeoGuardInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoGuard
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
