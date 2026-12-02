from http import HTTPStatus
from typing import Any, cast

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.seo_notice_feed import SeoNoticeFeed
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    locale: str | Unset = UNSET,
    limit: int | Unset = 20,
    if_none_match: str | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(if_none_match, Unset):
        headers["If-None-Match"] = str(if_none_match)

    params: dict[str, Any] = {}

    params["locale"] = locale

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/seo-connection/notices",
        "params": params,
    }

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | Error | SeoNoticeFeed | None:
    if response.status_code == 200:
        response_200 = SeoNoticeFeed.from_dict(response.json())

        return response_200

    if response.status_code == 304:
        response_304 = cast(Any, None)
        return response_304

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Any | Error | SeoNoticeFeed]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
    locale: str | Unset = UNSET,
    limit: int | Unset = 20,
    if_none_match: str | Unset = UNSET,
) -> Response[Any | Error | SeoNoticeFeed]:
    """The connected site's notices feed — credits, alerts and SEO Guard.

     What the Zinn® SEO plugin shows in wp-admin and may send from the site's own mailer: low balance,
    the 30-day run-out forecast, scheduled checks paused for credit, their resume, ranks that fell,
    backlinks lost, pages dropped from Google, AI answers that stopped or started quoting the site, new
    brand mentions, and every SEO Guard problem and its fix. Organization-wide notices (credits) and
    this site's own domain only, newest first, the last 90 days. Needs the `seo.notices` scope.

    Each item is rendered from the SAME template as the Zinn Digital® e-mail, in `locale` (a WordPress
    locale such as `de_DE` or a registry code; unknown falls back to English): `title` and `message` for
    the notice, `site_email` for the site's own mailer, with `default_on` saying whether the plugin
    sends it unless the site owner switched it off. Send `If-None-Match` with the last `ETag`; an
    unchanged feed answers `304` with no body. Cache for 15 minutes.

    Args:
        locale (str | Unset):
        limit (int | Unset):  Default: 20.
        if_none_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error | SeoNoticeFeed]
    """

    kwargs = _get_kwargs(
        locale=locale,
        limit=limit,
        if_none_match=if_none_match,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient,
    locale: str | Unset = UNSET,
    limit: int | Unset = 20,
    if_none_match: str | Unset = UNSET,
) -> Any | Error | SeoNoticeFeed | None:
    """The connected site's notices feed — credits, alerts and SEO Guard.

     What the Zinn® SEO plugin shows in wp-admin and may send from the site's own mailer: low balance,
    the 30-day run-out forecast, scheduled checks paused for credit, their resume, ranks that fell,
    backlinks lost, pages dropped from Google, AI answers that stopped or started quoting the site, new
    brand mentions, and every SEO Guard problem and its fix. Organization-wide notices (credits) and
    this site's own domain only, newest first, the last 90 days. Needs the `seo.notices` scope.

    Each item is rendered from the SAME template as the Zinn Digital® e-mail, in `locale` (a WordPress
    locale such as `de_DE` or a registry code; unknown falls back to English): `title` and `message` for
    the notice, `site_email` for the site's own mailer, with `default_on` saying whether the plugin
    sends it unless the site owner switched it off. Send `If-None-Match` with the last `ETag`; an
    unchanged feed answers `304` with no body. Cache for 15 minutes.

    Args:
        locale (str | Unset):
        limit (int | Unset):  Default: 20.
        if_none_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error | SeoNoticeFeed
    """

    return sync_detailed(
        client=client,
        locale=locale,
        limit=limit,
        if_none_match=if_none_match,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    locale: str | Unset = UNSET,
    limit: int | Unset = 20,
    if_none_match: str | Unset = UNSET,
) -> Response[Any | Error | SeoNoticeFeed]:
    """The connected site's notices feed — credits, alerts and SEO Guard.

     What the Zinn® SEO plugin shows in wp-admin and may send from the site's own mailer: low balance,
    the 30-day run-out forecast, scheduled checks paused for credit, their resume, ranks that fell,
    backlinks lost, pages dropped from Google, AI answers that stopped or started quoting the site, new
    brand mentions, and every SEO Guard problem and its fix. Organization-wide notices (credits) and
    this site's own domain only, newest first, the last 90 days. Needs the `seo.notices` scope.

    Each item is rendered from the SAME template as the Zinn Digital® e-mail, in `locale` (a WordPress
    locale such as `de_DE` or a registry code; unknown falls back to English): `title` and `message` for
    the notice, `site_email` for the site's own mailer, with `default_on` saying whether the plugin
    sends it unless the site owner switched it off. Send `If-None-Match` with the last `ETag`; an
    unchanged feed answers `304` with no body. Cache for 15 minutes.

    Args:
        locale (str | Unset):
        limit (int | Unset):  Default: 20.
        if_none_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error | SeoNoticeFeed]
    """

    kwargs = _get_kwargs(
        locale=locale,
        limit=limit,
        if_none_match=if_none_match,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient,
    locale: str | Unset = UNSET,
    limit: int | Unset = 20,
    if_none_match: str | Unset = UNSET,
) -> Any | Error | SeoNoticeFeed | None:
    """The connected site's notices feed — credits, alerts and SEO Guard.

     What the Zinn® SEO plugin shows in wp-admin and may send from the site's own mailer: low balance,
    the 30-day run-out forecast, scheduled checks paused for credit, their resume, ranks that fell,
    backlinks lost, pages dropped from Google, AI answers that stopped or started quoting the site, new
    brand mentions, and every SEO Guard problem and its fix. Organization-wide notices (credits) and
    this site's own domain only, newest first, the last 90 days. Needs the `seo.notices` scope.

    Each item is rendered from the SAME template as the Zinn Digital® e-mail, in `locale` (a WordPress
    locale such as `de_DE` or a registry code; unknown falls back to English): `title` and `message` for
    the notice, `site_email` for the site's own mailer, with `default_on` saying whether the plugin
    sends it unless the site owner switched it off. Send `If-None-Match` with the last `ETag`; an
    unchanged feed answers `304` with no body. Cache for 15 minutes.

    Args:
        locale (str | Unset):
        limit (int | Unset):  Default: 20.
        if_none_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error | SeoNoticeFeed
    """

    return (
        await asyncio_detailed(
            client=client,
            locale=locale,
            limit=limit,
            if_none_match=if_none_match,
        )
    ).parsed
