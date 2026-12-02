from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.set_seo_data_targets_body import SetSeoDataTargetsBody
from ...models.set_seo_data_targets_response_200 import SetSeoDataTargetsResponse200
from ...types import Response


def _get_kwargs(
    *,
    body: SetSeoDataTargetsBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/seo-connection/data-targets",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SetSeoDataTargetsResponse200 | None:
    if response.status_code == 200:
        response_200 = SetSeoDataTargetsResponse200.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SetSeoDataTargetsResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
    body: SetSeoDataTargetsBody,
) -> Response[Error | SetSeoDataTargetsResponse200]:
    """The competitors this site measures beside itself.

     Replaces the competitor list (up to 10; the site itself is always measured and cannot be removed).
    Every source the site tracks measures them on its next check. Needs `seo.run`.

    Args:
        body (SetSeoDataTargetsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SetSeoDataTargetsResponse200]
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
    body: SetSeoDataTargetsBody,
) -> Error | SetSeoDataTargetsResponse200 | None:
    """The competitors this site measures beside itself.

     Replaces the competitor list (up to 10; the site itself is always measured and cannot be removed).
    Every source the site tracks measures them on its next check. Needs `seo.run`.

    Args:
        body (SetSeoDataTargetsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SetSeoDataTargetsResponse200
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    body: SetSeoDataTargetsBody,
) -> Response[Error | SetSeoDataTargetsResponse200]:
    """The competitors this site measures beside itself.

     Replaces the competitor list (up to 10; the site itself is always measured and cannot be removed).
    Every source the site tracks measures them on its next check. Needs `seo.run`.

    Args:
        body (SetSeoDataTargetsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SetSeoDataTargetsResponse200]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient,
    body: SetSeoDataTargetsBody,
) -> Error | SetSeoDataTargetsResponse200 | None:
    """The competitors this site measures beside itself.

     Replaces the competitor list (up to 10; the site itself is always measured and cannot be removed).
    Every source the site tracks measures them on its next check. Needs `seo.run`.

    Args:
        body (SetSeoDataTargetsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SetSeoDataTargetsResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
