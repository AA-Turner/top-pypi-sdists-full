from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.create_seo_business_post_body import CreateSeoBusinessPostBody
from ...models.create_seo_business_post_response_201 import CreateSeoBusinessPostResponse201
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: CreateSeoBusinessPostBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/seo-connection/google/business/posts",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> CreateSeoBusinessPostResponse201 | Error | None:
    if response.status_code == 201:
        response_201 = CreateSeoBusinessPostResponse201.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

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
) -> Response[CreateSeoBusinessPostResponse201 | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
    body: CreateSeoBusinessPostBody,
) -> Response[CreateSeoBusinessPostResponse201 | Error]:
    """Publish a post on the chosen Business Profile location.

     A standard local post with an optional "Learn more" button to a page on this site and an optional
    photo (an https address Google fetches). Audited (`seo_google.post_created`). Needs the `business`
    grant and `seo.run`.

    Args:
        body (CreateSeoBusinessPostBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CreateSeoBusinessPostResponse201 | Error]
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
    body: CreateSeoBusinessPostBody,
) -> CreateSeoBusinessPostResponse201 | Error | None:
    """Publish a post on the chosen Business Profile location.

     A standard local post with an optional "Learn more" button to a page on this site and an optional
    photo (an https address Google fetches). Audited (`seo_google.post_created`). Needs the `business`
    grant and `seo.run`.

    Args:
        body (CreateSeoBusinessPostBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CreateSeoBusinessPostResponse201 | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    body: CreateSeoBusinessPostBody,
) -> Response[CreateSeoBusinessPostResponse201 | Error]:
    """Publish a post on the chosen Business Profile location.

     A standard local post with an optional "Learn more" button to a page on this site and an optional
    photo (an https address Google fetches). Audited (`seo_google.post_created`). Needs the `business`
    grant and `seo.run`.

    Args:
        body (CreateSeoBusinessPostBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CreateSeoBusinessPostResponse201 | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient,
    body: CreateSeoBusinessPostBody,
) -> CreateSeoBusinessPostResponse201 | Error | None:
    """Publish a post on the chosen Business Profile location.

     A standard local post with an optional "Learn more" button to a page on this site and an optional
    photo (an https address Google fetches). Audited (`seo_google.post_created`). Needs the `business`
    grant and `seo.run`.

    Args:
        body (CreateSeoBusinessPostBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CreateSeoBusinessPostResponse201 | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
