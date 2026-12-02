from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.deny_seo_connect_response_200 import DenySeoConnectResponse200
from ...models.error import Error
from ...models.seo_connect_answer import SeoConnectAnswer
from ...types import Response


def _get_kwargs(
    *,
    body: SeoConnectAnswer,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/seo-connect/deny",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> DenySeoConnectResponse200 | Error | None:
    if response.status_code == 200:
        response_200 = DenySeoConnectResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[DenySeoConnectResponse200 | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SeoConnectAnswer,
) -> Response[DenySeoConnectResponse200 | Error]:
    """Refuse a site connection request.

     Any signed-in person holding the code may refuse it; the site's next poll is `access_denied`. Single
    use, like `approveSeoConnect`.

    Args:
        body (SeoConnectAnswer):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DenySeoConnectResponse200 | Error]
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
    client: AuthenticatedClient | Client,
    body: SeoConnectAnswer,
) -> DenySeoConnectResponse200 | Error | None:
    """Refuse a site connection request.

     Any signed-in person holding the code may refuse it; the site's next poll is `access_denied`. Single
    use, like `approveSeoConnect`.

    Args:
        body (SeoConnectAnswer):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DenySeoConnectResponse200 | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SeoConnectAnswer,
) -> Response[DenySeoConnectResponse200 | Error]:
    """Refuse a site connection request.

     Any signed-in person holding the code may refuse it; the site's next poll is `access_denied`. Single
    use, like `approveSeoConnect`.

    Args:
        body (SeoConnectAnswer):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DenySeoConnectResponse200 | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: SeoConnectAnswer,
) -> DenySeoConnectResponse200 | Error | None:
    """Refuse a site connection request.

     Any signed-in person holding the code may refuse it; the site's next poll is `access_denied`. Single
    use, like `approveSeoConnect`.

    Args:
        body (SeoConnectAnswer):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DenySeoConnectResponse200 | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
