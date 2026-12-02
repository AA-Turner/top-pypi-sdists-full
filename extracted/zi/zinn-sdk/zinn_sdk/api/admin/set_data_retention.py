from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.data_retention_policy import DataRetentionPolicy
from ...models.error import Error
from ...models.set_data_retention_body import SetDataRetentionBody
from ...types import Response


def _get_kwargs(
    *,
    body: SetDataRetentionBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/admin/data-retention",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> DataRetentionPolicy | Error | None:
    if response.status_code == 200:
        response_200 = DataRetentionPolicy.from_dict(response.json())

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
) -> Response[DataRetentionPolicy | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SetDataRetentionBody,
) -> Response[DataRetentionPolicy | Error]:
    """Change the retention windows.

     Takes effect on the next daily sweep. ⛔ No window can be zero: the serializer refuses values outside
    the bounds, the database has check constraints saying the same, and the sweeps clamp whatever they
    read. Every change is audited with the values before and after (`platform.data_retention.changed`).

    Requires staff `hosting.security.manage`.

    Args:
        body (SetDataRetentionBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DataRetentionPolicy | Error]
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
    body: SetDataRetentionBody,
) -> DataRetentionPolicy | Error | None:
    """Change the retention windows.

     Takes effect on the next daily sweep. ⛔ No window can be zero: the serializer refuses values outside
    the bounds, the database has check constraints saying the same, and the sweeps clamp whatever they
    read. Every change is audited with the values before and after (`platform.data_retention.changed`).

    Requires staff `hosting.security.manage`.

    Args:
        body (SetDataRetentionBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DataRetentionPolicy | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SetDataRetentionBody,
) -> Response[DataRetentionPolicy | Error]:
    """Change the retention windows.

     Takes effect on the next daily sweep. ⛔ No window can be zero: the serializer refuses values outside
    the bounds, the database has check constraints saying the same, and the sweeps clamp whatever they
    read. Every change is audited with the values before and after (`platform.data_retention.changed`).

    Requires staff `hosting.security.manage`.

    Args:
        body (SetDataRetentionBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DataRetentionPolicy | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: SetDataRetentionBody,
) -> DataRetentionPolicy | Error | None:
    """Change the retention windows.

     Takes effect on the next daily sweep. ⛔ No window can be zero: the serializer refuses values outside
    the bounds, the database has check constraints saying the same, and the sweeps clamp whatever they
    read. Every change is audited with the values before and after (`platform.data_retention.changed`).

    Requires staff `hosting.security.manage`.

    Args:
        body (SetDataRetentionBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DataRetentionPolicy | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
