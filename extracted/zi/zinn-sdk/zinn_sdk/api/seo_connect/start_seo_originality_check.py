from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.seo_content_run import SeoContentRun
from ...models.seo_originality_input import SeoOriginalityInput
from ...types import Response


def _get_kwargs(
    *,
    body: SeoOriginalityInput,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/seo-connection/originality",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SeoContentRun | None:
    if response.status_code == 202:
        response_202 = SeoContentRun.from_dict(response.json())

        return response_202

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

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
) -> Response[Error | SeoContentRun]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
    body: SeoOriginalityInput,
) -> Response[Error | SeoContentRun]:
    """Search the web for a draft's sentences word for word. Spends credits.

     Needs the `seo.spend` scope. Up to 20 sentences of at least 8 words (only these leave the site,
    never the whole draft) are each searched as an exact quotation, in the background; read the answer
    with `getSeoOriginalityCheck`. Every sentence is debited up front (under the site's own spend, so
    its monthly limit counts it) and every sentence the search did not answer is refunded. A check that
    could not be started is refunded in full (`503`).

    Refused before anything is spent: no usable sentence or too many (`422`), not enough credit, the
    site's monthly limit or an account not in good standing (`403`).

    Args:
        body (SeoOriginalityInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoContentRun]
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
    body: SeoOriginalityInput,
) -> Error | SeoContentRun | None:
    """Search the web for a draft's sentences word for word. Spends credits.

     Needs the `seo.spend` scope. Up to 20 sentences of at least 8 words (only these leave the site,
    never the whole draft) are each searched as an exact quotation, in the background; read the answer
    with `getSeoOriginalityCheck`. Every sentence is debited up front (under the site's own spend, so
    its monthly limit counts it) and every sentence the search did not answer is refunded. A check that
    could not be started is refunded in full (`503`).

    Refused before anything is spent: no usable sentence or too many (`422`), not enough credit, the
    site's monthly limit or an account not in good standing (`403`).

    Args:
        body (SeoOriginalityInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoContentRun
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    body: SeoOriginalityInput,
) -> Response[Error | SeoContentRun]:
    """Search the web for a draft's sentences word for word. Spends credits.

     Needs the `seo.spend` scope. Up to 20 sentences of at least 8 words (only these leave the site,
    never the whole draft) are each searched as an exact quotation, in the background; read the answer
    with `getSeoOriginalityCheck`. Every sentence is debited up front (under the site's own spend, so
    its monthly limit counts it) and every sentence the search did not answer is refunded. A check that
    could not be started is refunded in full (`503`).

    Refused before anything is spent: no usable sentence or too many (`422`), not enough credit, the
    site's monthly limit or an account not in good standing (`403`).

    Args:
        body (SeoOriginalityInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoContentRun]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient,
    body: SeoOriginalityInput,
) -> Error | SeoContentRun | None:
    """Search the web for a draft's sentences word for word. Spends credits.

     Needs the `seo.spend` scope. Up to 20 sentences of at least 8 words (only these leave the site,
    never the whole draft) are each searched as an exact quotation, in the background; read the answer
    with `getSeoOriginalityCheck`. Every sentence is debited up front (under the site's own spend, so
    its monthly limit counts it) and every sentence the search did not answer is refunded. A check that
    could not be started is refunded in full (`503`).

    Refused before anything is spent: no usable sentence or too many (`422`), not enough credit, the
    site's monthly limit or an account not in good standing (`403`).

    Args:
        body (SeoOriginalityInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoContentRun
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
