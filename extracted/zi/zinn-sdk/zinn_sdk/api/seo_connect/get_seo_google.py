from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_seo_google_choices import GetSeoGoogleChoices
from ...models.seo_google_link import SeoGoogleLink
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    choices: GetSeoGoogleChoices | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_choices: str | Unset = UNSET
    if not isinstance(choices, Unset):
        json_choices = choices.value

    params["choices"] = json_choices

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/seo-connection/google",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SeoGoogleLink | None:
    if response.status_code == 200:
        response_200 = SeoGoogleLink.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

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
) -> Response[Error | SeoGoogleLink]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
    choices: GetSeoGoogleChoices | Unset = UNSET,
) -> Response[Error | SeoGoogleLink]:
    """Whether the site's own Google account is connected, and what it reads. Free.

     The connected site's link to its owner's own Google account (Zinn® SEO stage P11): which account,
    which features Google granted (`search_console`, `analytics`, `business`, `indexing`) and which
    Search Console property, GA4 property and Business Profile location the site reads. With `choices=1`
    it also lists the Search Console properties that cover this site's address and the GA4 properties
    whose web streams measure it (a few Google calls — for the settings screen); when exactly one of
    each covers the site it is chosen. Needs `seo.read`.

    Args:
        choices (GetSeoGoogleChoices | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoGoogleLink]
    """

    kwargs = _get_kwargs(
        choices=choices,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient,
    choices: GetSeoGoogleChoices | Unset = UNSET,
) -> Error | SeoGoogleLink | None:
    """Whether the site's own Google account is connected, and what it reads. Free.

     The connected site's link to its owner's own Google account (Zinn® SEO stage P11): which account,
    which features Google granted (`search_console`, `analytics`, `business`, `indexing`) and which
    Search Console property, GA4 property and Business Profile location the site reads. With `choices=1`
    it also lists the Search Console properties that cover this site's address and the GA4 properties
    whose web streams measure it (a few Google calls — for the settings screen); when exactly one of
    each covers the site it is chosen. Needs `seo.read`.

    Args:
        choices (GetSeoGoogleChoices | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoGoogleLink
    """

    return sync_detailed(
        client=client,
        choices=choices,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    choices: GetSeoGoogleChoices | Unset = UNSET,
) -> Response[Error | SeoGoogleLink]:
    """Whether the site's own Google account is connected, and what it reads. Free.

     The connected site's link to its owner's own Google account (Zinn® SEO stage P11): which account,
    which features Google granted (`search_console`, `analytics`, `business`, `indexing`) and which
    Search Console property, GA4 property and Business Profile location the site reads. With `choices=1`
    it also lists the Search Console properties that cover this site's address and the GA4 properties
    whose web streams measure it (a few Google calls — for the settings screen); when exactly one of
    each covers the site it is chosen. Needs `seo.read`.

    Args:
        choices (GetSeoGoogleChoices | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoGoogleLink]
    """

    kwargs = _get_kwargs(
        choices=choices,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient,
    choices: GetSeoGoogleChoices | Unset = UNSET,
) -> Error | SeoGoogleLink | None:
    """Whether the site's own Google account is connected, and what it reads. Free.

     The connected site's link to its owner's own Google account (Zinn® SEO stage P11): which account,
    which features Google granted (`search_console`, `analytics`, `business`, `indexing`) and which
    Search Console property, GA4 property and Business Profile location the site reads. With `choices=1`
    it also lists the Search Console properties that cover this site's address and the GA4 properties
    whose web streams measure it (a few Google calls — for the settings screen); when exactly one of
    each covers the site it is chosen. Needs `seo.read`.

    Args:
        choices (GetSeoGoogleChoices | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoGoogleLink
    """

    return (
        await asyncio_detailed(
            client=client,
            choices=choices,
        )
    ).parsed
