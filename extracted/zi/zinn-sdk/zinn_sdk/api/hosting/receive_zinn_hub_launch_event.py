from http import HTTPStatus
from typing import Any, cast

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.receive_zinn_hub_launch_event_body import ReceiveZinnHubLaunchEventBody
from ...models.receive_zinn_hub_launch_event_response_200 import ReceiveZinnHubLaunchEventResponse200
from ...types import Response


def _get_kwargs(
    *,
    body: ReceiveZinnHubLaunchEventBody,
    x_share_timestamp: str,
    x_share_signature: str,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    headers["X-Share-Timestamp"] = str(x_share_timestamp)

    headers["X-Share-Signature"] = str(x_share_signature)

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/webhooks/zinnhub-launches",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | ReceiveZinnHubLaunchEventResponse200 | None:
    if response.status_code == 200:
        response_200 = ReceiveZinnHubLaunchEventResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = cast(Any, None)
        return response_400

    if response.status_code == 401:
        response_401 = cast(Any, None)
        return response_401

    if response.status_code == 413:
        response_413 = cast(Any, None)
        return response_413

    if response.status_code == 503:
        response_503 = cast(Any, None)
        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Any | ReceiveZinnHubLaunchEventResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ReceiveZinnHubLaunchEventBody,
    x_share_timestamp: str,
    x_share_signature: str,
) -> Response[Any | ReceiveZinnHubLaunchEventResponse200]:
    """Take a status event from Zinn Hub® about a launch.

     **Unauthenticated by design**: `X-Share-Signature` is the hex HMAC-SHA256 over the time stamp,
    method and path, query and the SHA-256 of the raw body. A bad signature or a time stamp more than
    five minutes from our clock is `401`. Each event is taken once, and an older one never overwrites a
    newer one. Unknown fields are accepted and kept. Every answer but `200` is sent again later.

    Args:
        x_share_timestamp (str):
        x_share_signature (str):
        body (ReceiveZinnHubLaunchEventBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | ReceiveZinnHubLaunchEventResponse200]
    """

    kwargs = _get_kwargs(
        body=body,
        x_share_timestamp=x_share_timestamp,
        x_share_signature=x_share_signature,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: ReceiveZinnHubLaunchEventBody,
    x_share_timestamp: str,
    x_share_signature: str,
) -> Any | ReceiveZinnHubLaunchEventResponse200 | None:
    """Take a status event from Zinn Hub® about a launch.

     **Unauthenticated by design**: `X-Share-Signature` is the hex HMAC-SHA256 over the time stamp,
    method and path, query and the SHA-256 of the raw body. A bad signature or a time stamp more than
    five minutes from our clock is `401`. Each event is taken once, and an older one never overwrites a
    newer one. Unknown fields are accepted and kept. Every answer but `200` is sent again later.

    Args:
        x_share_timestamp (str):
        x_share_signature (str):
        body (ReceiveZinnHubLaunchEventBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | ReceiveZinnHubLaunchEventResponse200
    """

    return sync_detailed(
        client=client,
        body=body,
        x_share_timestamp=x_share_timestamp,
        x_share_signature=x_share_signature,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ReceiveZinnHubLaunchEventBody,
    x_share_timestamp: str,
    x_share_signature: str,
) -> Response[Any | ReceiveZinnHubLaunchEventResponse200]:
    """Take a status event from Zinn Hub® about a launch.

     **Unauthenticated by design**: `X-Share-Signature` is the hex HMAC-SHA256 over the time stamp,
    method and path, query and the SHA-256 of the raw body. A bad signature or a time stamp more than
    five minutes from our clock is `401`. Each event is taken once, and an older one never overwrites a
    newer one. Unknown fields are accepted and kept. Every answer but `200` is sent again later.

    Args:
        x_share_timestamp (str):
        x_share_signature (str):
        body (ReceiveZinnHubLaunchEventBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | ReceiveZinnHubLaunchEventResponse200]
    """

    kwargs = _get_kwargs(
        body=body,
        x_share_timestamp=x_share_timestamp,
        x_share_signature=x_share_signature,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: ReceiveZinnHubLaunchEventBody,
    x_share_timestamp: str,
    x_share_signature: str,
) -> Any | ReceiveZinnHubLaunchEventResponse200 | None:
    """Take a status event from Zinn Hub® about a launch.

     **Unauthenticated by design**: `X-Share-Signature` is the hex HMAC-SHA256 over the time stamp,
    method and path, query and the SHA-256 of the raw body. A bad signature or a time stamp more than
    five minutes from our clock is `401`. Each event is taken once, and an older one never overwrites a
    newer one. Unknown fields are accepted and kept. Every answer but `200` is sent again later.

    Args:
        x_share_timestamp (str):
        x_share_signature (str):
        body (ReceiveZinnHubLaunchEventBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | ReceiveZinnHubLaunchEventResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            x_share_timestamp=x_share_timestamp,
            x_share_signature=x_share_signature,
        )
    ).parsed
