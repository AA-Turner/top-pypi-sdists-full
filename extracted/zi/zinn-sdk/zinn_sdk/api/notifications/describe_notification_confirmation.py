from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.describe_notification_confirmation_response_200 import DescribeNotificationConfirmationResponse200
from ...types import UNSET, Response


def _get_kwargs(
    *,
    token: str,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["token"] = token

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/notification-connections/confirm",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> DescribeNotificationConfirmationResponse200 | None:
    if response.status_code == 200:
        response_200 = DescribeNotificationConfirmationResponse200.from_dict(response.json())

        return response_200

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[DescribeNotificationConfirmationResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    token: str,
) -> Response[DescribeNotificationConfirmationResponse200]:
    """What a confirmation link is asking.

     Public and unauthenticated: the person clicking is very often an accountant or a colleague with no
    account here, and a confirmation behind a login wall cannot be completed by the one person it is
    addressed to.

    GET only DESCRIBES. Mail clients and scanners fetch links before a human sees them, so a confirming
    GET would be auto-clicked by the recipient's own mail infrastructure and double opt-in would
    silently become single opt-in.

    An unknown, expired or already-used token all answer `valid: false` identically - the endpoint must
    not become an oracle for which addresses an organisation has pending.

    Args:
        token (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DescribeNotificationConfirmationResponse200]
    """

    kwargs = _get_kwargs(
        token=token,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    token: str,
) -> DescribeNotificationConfirmationResponse200 | None:
    """What a confirmation link is asking.

     Public and unauthenticated: the person clicking is very often an accountant or a colleague with no
    account here, and a confirmation behind a login wall cannot be completed by the one person it is
    addressed to.

    GET only DESCRIBES. Mail clients and scanners fetch links before a human sees them, so a confirming
    GET would be auto-clicked by the recipient's own mail infrastructure and double opt-in would
    silently become single opt-in.

    An unknown, expired or already-used token all answer `valid: false` identically - the endpoint must
    not become an oracle for which addresses an organisation has pending.

    Args:
        token (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DescribeNotificationConfirmationResponse200
    """

    return sync_detailed(
        client=client,
        token=token,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    token: str,
) -> Response[DescribeNotificationConfirmationResponse200]:
    """What a confirmation link is asking.

     Public and unauthenticated: the person clicking is very often an accountant or a colleague with no
    account here, and a confirmation behind a login wall cannot be completed by the one person it is
    addressed to.

    GET only DESCRIBES. Mail clients and scanners fetch links before a human sees them, so a confirming
    GET would be auto-clicked by the recipient's own mail infrastructure and double opt-in would
    silently become single opt-in.

    An unknown, expired or already-used token all answer `valid: false` identically - the endpoint must
    not become an oracle for which addresses an organisation has pending.

    Args:
        token (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DescribeNotificationConfirmationResponse200]
    """

    kwargs = _get_kwargs(
        token=token,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    token: str,
) -> DescribeNotificationConfirmationResponse200 | None:
    """What a confirmation link is asking.

     Public and unauthenticated: the person clicking is very often an accountant or a colleague with no
    account here, and a confirmation behind a login wall cannot be completed by the one person it is
    addressed to.

    GET only DESCRIBES. Mail clients and scanners fetch links before a human sees them, so a confirming
    GET would be auto-clicked by the recipient's own mail infrastructure and double opt-in would
    silently become single opt-in.

    An unknown, expired or already-used token all answer `valid: false` identically - the endpoint must
    not become an oracle for which addresses an organisation has pending.

    Args:
        token (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DescribeNotificationConfirmationResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            token=token,
        )
    ).parsed
