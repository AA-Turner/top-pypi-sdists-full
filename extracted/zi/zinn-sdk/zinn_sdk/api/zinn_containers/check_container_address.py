from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.check_container_address_response_200 import CheckContainerAddressResponse200
from ...models.error import Error
from ...types import UNSET, Response


def _get_kwargs(
    app_id: UUID,
    *,
    name: str,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["name"] = name

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/containers/{app_id}/address".format(
            app_id=quote(str(app_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> CheckContainerAddressResponse200 | Error | None:
    if response.status_code == 200:
        response_200 = CheckContainerAddressResponse200.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[CheckContainerAddressResponse200 | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    name: str,
) -> Response[CheckContainerAddressResponse200 | Error]:
    """Check whether a free address name is available for this app.

     ZDQ-05. Gated on `hosting.deploy.manage`. Called as the customer types: refuses a bad format, a
    reserved or brand-like name, an abusive word, or a name another app holds (including an old address
    still redirecting). `reason` is one of `format`, `reserved`, `brand`, `blocked`, `taken`, `same`.

    Args:
        app_id (UUID):
        name (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CheckContainerAddressResponse200 | Error]
    """

    kwargs = _get_kwargs(
        app_id=app_id,
        name=name,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    name: str,
) -> CheckContainerAddressResponse200 | Error | None:
    """Check whether a free address name is available for this app.

     ZDQ-05. Gated on `hosting.deploy.manage`. Called as the customer types: refuses a bad format, a
    reserved or brand-like name, an abusive word, or a name another app holds (including an old address
    still redirecting). `reason` is one of `format`, `reserved`, `brand`, `blocked`, `taken`, `same`.

    Args:
        app_id (UUID):
        name (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CheckContainerAddressResponse200 | Error
    """

    return sync_detailed(
        app_id=app_id,
        client=client,
        name=name,
    ).parsed


async def asyncio_detailed(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    name: str,
) -> Response[CheckContainerAddressResponse200 | Error]:
    """Check whether a free address name is available for this app.

     ZDQ-05. Gated on `hosting.deploy.manage`. Called as the customer types: refuses a bad format, a
    reserved or brand-like name, an abusive word, or a name another app holds (including an old address
    still redirecting). `reason` is one of `format`, `reserved`, `brand`, `blocked`, `taken`, `same`.

    Args:
        app_id (UUID):
        name (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CheckContainerAddressResponse200 | Error]
    """

    kwargs = _get_kwargs(
        app_id=app_id,
        name=name,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    name: str,
) -> CheckContainerAddressResponse200 | Error | None:
    """Check whether a free address name is available for this app.

     ZDQ-05. Gated on `hosting.deploy.manage`. Called as the customer types: refuses a bad format, a
    reserved or brand-like name, an abusive word, or a name another app holds (including an old address
    still redirecting). `reason` is one of `format`, `reserved`, `brand`, `blocked`, `taken`, `same`.

    Args:
        app_id (UUID):
        name (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CheckContainerAddressResponse200 | Error
    """

    return (
        await asyncio_detailed(
            app_id=app_id,
            client=client,
            name=name,
        )
    ).parsed
