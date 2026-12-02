from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_seo_crux_form_factor import GetSeoCruxFormFactor
from ...models.get_seo_crux_scope import GetSeoCruxScope
from ...models.seo_crux import SeoCrux
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    url_query: str | Unset = UNSET,
    scope: GetSeoCruxScope | Unset = GetSeoCruxScope.ORIGIN,
    form_factor: GetSeoCruxFormFactor | Unset = GetSeoCruxFormFactor.PHONE,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["url"] = url_query

    json_scope: str | Unset = UNSET
    if not isinstance(scope, Unset):
        json_scope = scope.value

    params["scope"] = json_scope

    json_form_factor: str | Unset = UNSET
    if not isinstance(form_factor, Unset):
        json_form_factor = form_factor.value

    params["form_factor"] = json_form_factor

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/seo-connection/crux",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SeoCrux | None:
    if response.status_code == 200:
        response_200 = SeoCrux.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | SeoCrux]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
    url_query: str | Unset = UNSET,
    scope: GetSeoCruxScope | Unset = GetSeoCruxScope.ORIGIN,
    form_factor: GetSeoCruxFormFactor | Unset = GetSeoCruxFormFactor.PHONE,
) -> Response[Error | SeoCrux]:
    """Real-visitor Core Web Vitals (Chrome UX Report) for the site. Free.

     What real Chrome users experienced on the connected site's origin (or one of its pages) over
    Google's rolling 28 days: p75 and the good / needs-improvement / poor split for LCP, INP, CLS, FCP
    and TTFB, and Google's Core Web Vitals assessment. Read from the CrUX API, or from the same record
    inside PageSpeed Insights; cached a day per origin or page and form factor (`cached`). A site below
    CrUX's traffic threshold is `has_data: false` — an answer, not an error; a page never borrows its
    origin's numbers. Free. Needs `seo.read`.

    Args:
        url_query (str | Unset):
        scope (GetSeoCruxScope | Unset):  Default: GetSeoCruxScope.ORIGIN.
        form_factor (GetSeoCruxFormFactor | Unset):  Default: GetSeoCruxFormFactor.PHONE.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoCrux]
    """

    kwargs = _get_kwargs(
        url_query=url_query,
        scope=scope,
        form_factor=form_factor,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient,
    url_query: str | Unset = UNSET,
    scope: GetSeoCruxScope | Unset = GetSeoCruxScope.ORIGIN,
    form_factor: GetSeoCruxFormFactor | Unset = GetSeoCruxFormFactor.PHONE,
) -> Error | SeoCrux | None:
    """Real-visitor Core Web Vitals (Chrome UX Report) for the site. Free.

     What real Chrome users experienced on the connected site's origin (or one of its pages) over
    Google's rolling 28 days: p75 and the good / needs-improvement / poor split for LCP, INP, CLS, FCP
    and TTFB, and Google's Core Web Vitals assessment. Read from the CrUX API, or from the same record
    inside PageSpeed Insights; cached a day per origin or page and form factor (`cached`). A site below
    CrUX's traffic threshold is `has_data: false` — an answer, not an error; a page never borrows its
    origin's numbers. Free. Needs `seo.read`.

    Args:
        url_query (str | Unset):
        scope (GetSeoCruxScope | Unset):  Default: GetSeoCruxScope.ORIGIN.
        form_factor (GetSeoCruxFormFactor | Unset):  Default: GetSeoCruxFormFactor.PHONE.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoCrux
    """

    return sync_detailed(
        client=client,
        url_query=url_query,
        scope=scope,
        form_factor=form_factor,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    url_query: str | Unset = UNSET,
    scope: GetSeoCruxScope | Unset = GetSeoCruxScope.ORIGIN,
    form_factor: GetSeoCruxFormFactor | Unset = GetSeoCruxFormFactor.PHONE,
) -> Response[Error | SeoCrux]:
    """Real-visitor Core Web Vitals (Chrome UX Report) for the site. Free.

     What real Chrome users experienced on the connected site's origin (or one of its pages) over
    Google's rolling 28 days: p75 and the good / needs-improvement / poor split for LCP, INP, CLS, FCP
    and TTFB, and Google's Core Web Vitals assessment. Read from the CrUX API, or from the same record
    inside PageSpeed Insights; cached a day per origin or page and form factor (`cached`). A site below
    CrUX's traffic threshold is `has_data: false` — an answer, not an error; a page never borrows its
    origin's numbers. Free. Needs `seo.read`.

    Args:
        url_query (str | Unset):
        scope (GetSeoCruxScope | Unset):  Default: GetSeoCruxScope.ORIGIN.
        form_factor (GetSeoCruxFormFactor | Unset):  Default: GetSeoCruxFormFactor.PHONE.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoCrux]
    """

    kwargs = _get_kwargs(
        url_query=url_query,
        scope=scope,
        form_factor=form_factor,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient,
    url_query: str | Unset = UNSET,
    scope: GetSeoCruxScope | Unset = GetSeoCruxScope.ORIGIN,
    form_factor: GetSeoCruxFormFactor | Unset = GetSeoCruxFormFactor.PHONE,
) -> Error | SeoCrux | None:
    """Real-visitor Core Web Vitals (Chrome UX Report) for the site. Free.

     What real Chrome users experienced on the connected site's origin (or one of its pages) over
    Google's rolling 28 days: p75 and the good / needs-improvement / poor split for LCP, INP, CLS, FCP
    and TTFB, and Google's Core Web Vitals assessment. Read from the CrUX API, or from the same record
    inside PageSpeed Insights; cached a day per origin or page and form factor (`cached`). A site below
    CrUX's traffic threshold is `has_data: false` — an answer, not an error; a page never borrows its
    origin's numbers. Free. Needs `seo.read`.

    Args:
        url_query (str | Unset):
        scope (GetSeoCruxScope | Unset):  Default: GetSeoCruxScope.ORIGIN.
        form_factor (GetSeoCruxFormFactor | Unset):  Default: GetSeoCruxFormFactor.PHONE.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoCrux
    """

    return (
        await asyncio_detailed(
            client=client,
            url_query=url_query,
            scope=scope,
            form_factor=form_factor,
        )
    ).parsed
