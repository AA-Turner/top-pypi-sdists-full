from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.seo_site_check import SeoSiteCheck
from ...models.seo_site_check_input import SeoSiteCheckInput
from ...types import Response


def _get_kwargs(
    *,
    body: SeoSiteCheckInput,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/seo-connection/lab-tests",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SeoSiteCheck | None:
    if response.status_code == 202:
        response_202 = SeoSiteCheck.from_dict(response.json())

        return response_202

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SeoSiteCheck]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
    body: SeoSiteCheckInput,
) -> Response[Error | SeoSiteCheck]:
    """Lighthouse lab test of one page on our own runner. Free on Zinn Digital® hosting.

     Performance, accessibility, best practices and SEO scores with the Core Web Vitals and the biggest
    opportunities. Free when the page is on a site this organization hosts with Zinn Digital®; otherwise
    one `audit_page` unit of Zinn® credits (`getSeoAccount`), debited up front and refunded in full when
    no reading comes back, and needing `seo.spend`. Refused before anything is spent: another host
    (`422`), not enough credit, the site's monthly limit or an account not in good standing (`403`).
    Runs in the background: read it with `getSeoSiteCheck`.

    Args:
        body (SeoSiteCheckInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoSiteCheck]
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
    body: SeoSiteCheckInput,
) -> Error | SeoSiteCheck | None:
    """Lighthouse lab test of one page on our own runner. Free on Zinn Digital® hosting.

     Performance, accessibility, best practices and SEO scores with the Core Web Vitals and the biggest
    opportunities. Free when the page is on a site this organization hosts with Zinn Digital®; otherwise
    one `audit_page` unit of Zinn® credits (`getSeoAccount`), debited up front and refunded in full when
    no reading comes back, and needing `seo.spend`. Refused before anything is spent: another host
    (`422`), not enough credit, the site's monthly limit or an account not in good standing (`403`).
    Runs in the background: read it with `getSeoSiteCheck`.

    Args:
        body (SeoSiteCheckInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoSiteCheck
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    body: SeoSiteCheckInput,
) -> Response[Error | SeoSiteCheck]:
    """Lighthouse lab test of one page on our own runner. Free on Zinn Digital® hosting.

     Performance, accessibility, best practices and SEO scores with the Core Web Vitals and the biggest
    opportunities. Free when the page is on a site this organization hosts with Zinn Digital®; otherwise
    one `audit_page` unit of Zinn® credits (`getSeoAccount`), debited up front and refunded in full when
    no reading comes back, and needing `seo.spend`. Refused before anything is spent: another host
    (`422`), not enough credit, the site's monthly limit or an account not in good standing (`403`).
    Runs in the background: read it with `getSeoSiteCheck`.

    Args:
        body (SeoSiteCheckInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoSiteCheck]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient,
    body: SeoSiteCheckInput,
) -> Error | SeoSiteCheck | None:
    """Lighthouse lab test of one page on our own runner. Free on Zinn Digital® hosting.

     Performance, accessibility, best practices and SEO scores with the Core Web Vitals and the biggest
    opportunities. Free when the page is on a site this organization hosts with Zinn Digital®; otherwise
    one `audit_page` unit of Zinn® credits (`getSeoAccount`), debited up front and refunded in full when
    no reading comes back, and needing `seo.spend`. Refused before anything is spent: another host
    (`422`), not enough credit, the site's monthly limit or an account not in good standing (`403`).
    Runs in the background: read it with `getSeoSiteCheck`.

    Args:
        body (SeoSiteCheckInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoSiteCheck
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
