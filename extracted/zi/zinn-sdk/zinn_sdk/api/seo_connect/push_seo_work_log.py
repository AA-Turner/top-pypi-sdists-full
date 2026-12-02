from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.push_seo_work_log_body import PushSeoWorkLogBody
from ...models.push_seo_work_log_response_200 import PushSeoWorkLogResponse200
from ...types import Response


def _get_kwargs(
    *,
    body: PushSeoWorkLogBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/seo-connection/work-log",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PushSeoWorkLogResponse200 | None:
    if response.status_code == 200:
        response_200 = PushSeoWorkLogResponse200.from_dict(response.json())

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


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | PushSeoWorkLogResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
    body: PushSeoWorkLogBody,
) -> Response[Error | PushSeoWorkLogResponse200]:
    """The plugin reports what it did on the site, for the client's report.

     Zinn® SEO stage E5. Counts per day and kind (never page titles or content), idempotent on each
    entry's `id`: a night sent twice is the same rows. At most 500 entries per call; the whole call is
    refused on the first bad entry, with its index. Feeds the "Work done on the site" section of white-
    label client reports. Needs the `seo.run` scope.

    Args:
        body (PushSeoWorkLogBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PushSeoWorkLogResponse200]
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
    body: PushSeoWorkLogBody,
) -> Error | PushSeoWorkLogResponse200 | None:
    """The plugin reports what it did on the site, for the client's report.

     Zinn® SEO stage E5. Counts per day and kind (never page titles or content), idempotent on each
    entry's `id`: a night sent twice is the same rows. At most 500 entries per call; the whole call is
    refused on the first bad entry, with its index. Feeds the "Work done on the site" section of white-
    label client reports. Needs the `seo.run` scope.

    Args:
        body (PushSeoWorkLogBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PushSeoWorkLogResponse200
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    body: PushSeoWorkLogBody,
) -> Response[Error | PushSeoWorkLogResponse200]:
    """The plugin reports what it did on the site, for the client's report.

     Zinn® SEO stage E5. Counts per day and kind (never page titles or content), idempotent on each
    entry's `id`: a night sent twice is the same rows. At most 500 entries per call; the whole call is
    refused on the first bad entry, with its index. Feeds the "Work done on the site" section of white-
    label client reports. Needs the `seo.run` scope.

    Args:
        body (PushSeoWorkLogBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PushSeoWorkLogResponse200]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient,
    body: PushSeoWorkLogBody,
) -> Error | PushSeoWorkLogResponse200 | None:
    """The plugin reports what it did on the site, for the client's report.

     Zinn® SEO stage E5. Counts per day and kind (never page titles or content), idempotent on each
    entry's `id`: a night sent twice is the same rows. At most 500 entries per call; the whole call is
    refused on the first bad entry, with its index. Feeds the "Work done on the site" section of white-
    label client reports. Needs the `seo.run` scope.

    Args:
        body (PushSeoWorkLogBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PushSeoWorkLogResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
