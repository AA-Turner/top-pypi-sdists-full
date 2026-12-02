from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.receive_email_marketing_provider_webhook_body import ReceiveEmailMarketingProviderWebhookBody
from ...models.receive_email_marketing_provider_webhook_response_200 import (
    ReceiveEmailMarketingProviderWebhookResponse200,
)
from ...types import UNSET, Response, Unset


def _get_kwargs(
    connection_id: UUID,
    *,
    body: ReceiveEmailMarketingProviderWebhookBody,
    t: str | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    params: dict[str, Any] = {}

    params["t"] = t

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/webhooks/email-marketing/{connection_id}".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | ReceiveEmailMarketingProviderWebhookResponse200 | None:
    if response.status_code == 200:
        response_200 = ReceiveEmailMarketingProviderWebhookResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = cast(Any, None)
        return response_400

    if response.status_code == 401:
        response_401 = cast(Any, None)
        return response_401

    if response.status_code == 404:
        response_404 = cast(Any, None)
        return response_404

    if response.status_code == 503:
        response_503 = cast(Any, None)
        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Any | ReceiveEmailMarketingProviderWebhookResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ReceiveEmailMarketingProviderWebhookBody,
    t: str | Unset = UNSET,
) -> Response[Any | ReceiveEmailMarketingProviderWebhookResponse200]:
    """A customer's own e-mail provider's delivery events for one sending connection.

     **Unauthenticated by design**: the connection's provider scheme is the authentication, checked with
    the secret stored for THIS connection: `svix` (signature over the raw body, at most five minutes
    old), `mailgun_hmac` (the signed timestamp + token, at most five minutes old), `url_token` and `sns`
    (the `t` query token minted by `setEmailMarketingSenderWebhook`; an SNS subscription confirmation is
    followed only to an Amazon SNS host and answers `subscribed`). `401` when it does not verify. Each
    of the catalogue's ESPs is parsed; only delivered, permanent bounce and complaint events count,
    matched to the latest send to that address through this connection in the last 14 days; a bounce or
    complaint suppresses the address at once. Anything else is acknowledged with `200` and ignored.
    Redelivery is a no-op.

    Args:
        connection_id (UUID):
        t (str | Unset):
        body (ReceiveEmailMarketingProviderWebhookBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | ReceiveEmailMarketingProviderWebhookResponse200]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        body=body,
        t=t,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ReceiveEmailMarketingProviderWebhookBody,
    t: str | Unset = UNSET,
) -> Any | ReceiveEmailMarketingProviderWebhookResponse200 | None:
    """A customer's own e-mail provider's delivery events for one sending connection.

     **Unauthenticated by design**: the connection's provider scheme is the authentication, checked with
    the secret stored for THIS connection: `svix` (signature over the raw body, at most five minutes
    old), `mailgun_hmac` (the signed timestamp + token, at most five minutes old), `url_token` and `sns`
    (the `t` query token minted by `setEmailMarketingSenderWebhook`; an SNS subscription confirmation is
    followed only to an Amazon SNS host and answers `subscribed`). `401` when it does not verify. Each
    of the catalogue's ESPs is parsed; only delivered, permanent bounce and complaint events count,
    matched to the latest send to that address through this connection in the last 14 days; a bounce or
    complaint suppresses the address at once. Anything else is acknowledged with `200` and ignored.
    Redelivery is a no-op.

    Args:
        connection_id (UUID):
        t (str | Unset):
        body (ReceiveEmailMarketingProviderWebhookBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | ReceiveEmailMarketingProviderWebhookResponse200
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
        body=body,
        t=t,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ReceiveEmailMarketingProviderWebhookBody,
    t: str | Unset = UNSET,
) -> Response[Any | ReceiveEmailMarketingProviderWebhookResponse200]:
    """A customer's own e-mail provider's delivery events for one sending connection.

     **Unauthenticated by design**: the connection's provider scheme is the authentication, checked with
    the secret stored for THIS connection: `svix` (signature over the raw body, at most five minutes
    old), `mailgun_hmac` (the signed timestamp + token, at most five minutes old), `url_token` and `sns`
    (the `t` query token minted by `setEmailMarketingSenderWebhook`; an SNS subscription confirmation is
    followed only to an Amazon SNS host and answers `subscribed`). `401` when it does not verify. Each
    of the catalogue's ESPs is parsed; only delivered, permanent bounce and complaint events count,
    matched to the latest send to that address through this connection in the last 14 days; a bounce or
    complaint suppresses the address at once. Anything else is acknowledged with `200` and ignored.
    Redelivery is a no-op.

    Args:
        connection_id (UUID):
        t (str | Unset):
        body (ReceiveEmailMarketingProviderWebhookBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | ReceiveEmailMarketingProviderWebhookResponse200]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        body=body,
        t=t,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ReceiveEmailMarketingProviderWebhookBody,
    t: str | Unset = UNSET,
) -> Any | ReceiveEmailMarketingProviderWebhookResponse200 | None:
    """A customer's own e-mail provider's delivery events for one sending connection.

     **Unauthenticated by design**: the connection's provider scheme is the authentication, checked with
    the secret stored for THIS connection: `svix` (signature over the raw body, at most five minutes
    old), `mailgun_hmac` (the signed timestamp + token, at most five minutes old), `url_token` and `sns`
    (the `t` query token minted by `setEmailMarketingSenderWebhook`; an SNS subscription confirmation is
    followed only to an Amazon SNS host and answers `subscribed`). `401` when it does not verify. Each
    of the catalogue's ESPs is parsed; only delivered, permanent bounce and complaint events count,
    matched to the latest send to that address through this connection in the last 14 days; a bounce or
    complaint suppresses the address at once. Anything else is acknowledged with `200` and ignored.
    Redelivery is a no-op.

    Args:
        connection_id (UUID):
        t (str | Unset):
        body (ReceiveEmailMarketingProviderWebhookBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | ReceiveEmailMarketingProviderWebhookResponse200
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
            body=body,
            t=t,
        )
    ).parsed
