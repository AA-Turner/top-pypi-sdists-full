from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.container_wake_state import ContainerWakeState
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    host: str | Unset = UNSET,
    x_zinn_wake_host: str | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(x_zinn_wake_host, Unset):
        headers["X-Zinn-Wake-Host"] = str(x_zinn_wake_host)

    params: dict[str, Any] = {}

    params["host"] = host

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/public/containers/wake",
        "params": params,
    }

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> ContainerWakeState | None:
    if response.status_code == 200:
        response_200 = ContainerWakeState.from_dict(response.json())

        return response_200

    if response.status_code == 202:
        response_202 = ContainerWakeState.from_dict(response.json())

        return response_202

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[ContainerWakeState]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    host: str | Unset = UNSET,
    x_zinn_wake_host: str | Unset = UNSET,
) -> Response[ContainerWakeState]:
    """Wake a sleeping free Zinn® Deploy app.

     Called by the app's own "waking up" page (every request to a sleeping app's address is mirrored
    here, so an API client or webhook wakes it too). One compare-and-set per sleep lets exactly one wake
    through; the rest read the state. Anonymous: it grants nothing a request to the app's address does
    not. Answers the state only, never the owner or plan.

    Args:
        host (str | Unset):  Example: my-app.zinndeploy.app.
        x_zinn_wake_host (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContainerWakeState]
    """

    kwargs = _get_kwargs(
        host=host,
        x_zinn_wake_host=x_zinn_wake_host,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    host: str | Unset = UNSET,
    x_zinn_wake_host: str | Unset = UNSET,
) -> ContainerWakeState | None:
    """Wake a sleeping free Zinn® Deploy app.

     Called by the app's own "waking up" page (every request to a sleeping app's address is mirrored
    here, so an API client or webhook wakes it too). One compare-and-set per sleep lets exactly one wake
    through; the rest read the state. Anonymous: it grants nothing a request to the app's address does
    not. Answers the state only, never the owner or plan.

    Args:
        host (str | Unset):  Example: my-app.zinndeploy.app.
        x_zinn_wake_host (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContainerWakeState
    """

    return sync_detailed(
        client=client,
        host=host,
        x_zinn_wake_host=x_zinn_wake_host,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    host: str | Unset = UNSET,
    x_zinn_wake_host: str | Unset = UNSET,
) -> Response[ContainerWakeState]:
    """Wake a sleeping free Zinn® Deploy app.

     Called by the app's own "waking up" page (every request to a sleeping app's address is mirrored
    here, so an API client or webhook wakes it too). One compare-and-set per sleep lets exactly one wake
    through; the rest read the state. Anonymous: it grants nothing a request to the app's address does
    not. Answers the state only, never the owner or plan.

    Args:
        host (str | Unset):  Example: my-app.zinndeploy.app.
        x_zinn_wake_host (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContainerWakeState]
    """

    kwargs = _get_kwargs(
        host=host,
        x_zinn_wake_host=x_zinn_wake_host,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    host: str | Unset = UNSET,
    x_zinn_wake_host: str | Unset = UNSET,
) -> ContainerWakeState | None:
    """Wake a sleeping free Zinn® Deploy app.

     Called by the app's own "waking up" page (every request to a sleeping app's address is mirrored
    here, so an API client or webhook wakes it too). One compare-and-set per sleep lets exactly one wake
    through; the rest read the state. Anonymous: it grants nothing a request to the app's address does
    not. Answers the state only, never the owner or plan.

    Args:
        host (str | Unset):  Example: my-app.zinndeploy.app.
        x_zinn_wake_host (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContainerWakeState
    """

    return (
        await asyncio_detailed(
            client=client,
            host=host,
            x_zinn_wake_host=x_zinn_wake_host,
        )
    ).parsed
