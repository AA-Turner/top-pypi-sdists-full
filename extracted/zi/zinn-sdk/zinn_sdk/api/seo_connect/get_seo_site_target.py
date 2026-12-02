from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.visibility_target import VisibilityTarget
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/seo-connection/target",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | VisibilityTarget | None:
    if response.status_code == 200:
        response_200 = VisibilityTarget.from_dict(response.json())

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
) -> Response[Error | VisibilityTarget]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
) -> Response[Error | VisibilityTarget]:
    """The connected site's own watch-list row, created on first use.

     Every Zinn® SEO tool works on this row: read and change it with the
    `/v1/visibility/targets/{targetId}/*` operations using the same `zsc_` token. The first call creates
    it for the site's own domain (or adopts the organization's existing row for that domain, without
    changing who pays for it), with no products switched on. Switch products on with
    `updateVisibilityTarget` — `funding: credits` makes the ones the plan does not hold pay-per-use.

    A connected site reaches this row only: another target of its organization answers `404`, and it
    cannot add a domain (`403`, `refusal.seoConnect.ownSiteOnly`).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | VisibilityTarget]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient,
) -> Error | VisibilityTarget | None:
    """The connected site's own watch-list row, created on first use.

     Every Zinn® SEO tool works on this row: read and change it with the
    `/v1/visibility/targets/{targetId}/*` operations using the same `zsc_` token. The first call creates
    it for the site's own domain (or adopts the organization's existing row for that domain, without
    changing who pays for it), with no products switched on. Switch products on with
    `updateVisibilityTarget` — `funding: credits` makes the ones the plan does not hold pay-per-use.

    A connected site reaches this row only: another target of its organization answers `404`, and it
    cannot add a domain (`403`, `refusal.seoConnect.ownSiteOnly`).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | VisibilityTarget
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
) -> Response[Error | VisibilityTarget]:
    """The connected site's own watch-list row, created on first use.

     Every Zinn® SEO tool works on this row: read and change it with the
    `/v1/visibility/targets/{targetId}/*` operations using the same `zsc_` token. The first call creates
    it for the site's own domain (or adopts the organization's existing row for that domain, without
    changing who pays for it), with no products switched on. Switch products on with
    `updateVisibilityTarget` — `funding: credits` makes the ones the plan does not hold pay-per-use.

    A connected site reaches this row only: another target of its organization answers `404`, and it
    cannot add a domain (`403`, `refusal.seoConnect.ownSiteOnly`).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | VisibilityTarget]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient,
) -> Error | VisibilityTarget | None:
    """The connected site's own watch-list row, created on first use.

     Every Zinn® SEO tool works on this row: read and change it with the
    `/v1/visibility/targets/{targetId}/*` operations using the same `zsc_` token. The first call creates
    it for the site's own domain (or adopts the organization's existing row for that domain, without
    changing who pays for it), with no products switched on. Switch products on with
    `updateVisibilityTarget` — `funding: credits` makes the ones the plan does not hold pay-per-use.

    A connected site reaches this row only: another target of its organization answers `404`, and it
    cannot add a domain (`403`, `refusal.seoConnect.ownSiteOnly`).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | VisibilityTarget
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
