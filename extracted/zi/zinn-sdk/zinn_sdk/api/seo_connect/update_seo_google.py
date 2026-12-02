from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.seo_google_link import SeoGoogleLink
from ...models.update_seo_google_body import UpdateSeoGoogleBody
from ...types import Response


def _get_kwargs(
    *,
    body: UpdateSeoGoogleBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/seo-connection/google",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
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

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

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
    body: UpdateSeoGoogleBody,
) -> Response[Error | SeoGoogleLink]:
    """Choose the Search Console property, GA4 property and Business Profile location.

     Each choice is checked against what Google says the connected account can see, and a Search Console
    or GA4 property must cover this site's address. An empty string clears a choice; an absent field is
    left as it is. Audited (`seo_google.updated`). Needs `seo.run`.

    Args:
        body (UpdateSeoGoogleBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoGoogleLink]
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
    body: UpdateSeoGoogleBody,
) -> Error | SeoGoogleLink | None:
    """Choose the Search Console property, GA4 property and Business Profile location.

     Each choice is checked against what Google says the connected account can see, and a Search Console
    or GA4 property must cover this site's address. An empty string clears a choice; an absent field is
    left as it is. Audited (`seo_google.updated`). Needs `seo.run`.

    Args:
        body (UpdateSeoGoogleBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoGoogleLink
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    body: UpdateSeoGoogleBody,
) -> Response[Error | SeoGoogleLink]:
    """Choose the Search Console property, GA4 property and Business Profile location.

     Each choice is checked against what Google says the connected account can see, and a Search Console
    or GA4 property must cover this site's address. An empty string clears a choice; an absent field is
    left as it is. Audited (`seo_google.updated`). Needs `seo.run`.

    Args:
        body (UpdateSeoGoogleBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoGoogleLink]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient,
    body: UpdateSeoGoogleBody,
) -> Error | SeoGoogleLink | None:
    """Choose the Search Console property, GA4 property and Business Profile location.

     Each choice is checked against what Google says the connected account can see, and a Search Console
    or GA4 property must cover this site's address. An empty string clears a choice; an absent field is
    left as it is. Audited (`seo_google.updated`). Needs `seo.run`.

    Args:
        body (UpdateSeoGoogleBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoGoogleLink
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
